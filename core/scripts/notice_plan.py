"""Bind explicit Claude Agent inputs to pending steps in a local Markdown plan."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
from install import claude_profile_model, parse_agent_source
from links import redirected
from notice_fields import parse_list, parse_manifest
from route import worker_model


MAX_PLAN_BYTES = 1024 * 1024
REVIEW_PROFILES = {"ah-reviewer": "reviewer", "ah-security-reviewer": "security-reviewer"}
SELECTOR = {"id", "step", "role", "scope", "purpose", "prompt", "approval",
            "outside", "plan_attack", "second_opinion"}
# Count a step even with a different checkbox state, unknown tier or deferred marker.
STEP = re.compile(r" {0,3}[-*+]\s+\[[^]]*\]\s+([0-9]+[a-z]?)\.(?=\s|$)")
PENDING = re.compile(r"- \[ \] [0-9]+[a-z]?\. \[(light|standard|deep)\] "
                     r"(?:\[(?:ui|browser|security|critic|second-review|full-check|parallel)\] )*"
                     r"[^\s\[].*")
BLOCK = re.compile(r"<!--|-->|<(/?)(pre|code|script|style|textarea)(?=[\s>]|$)", re.I)
HTML_TAG = re.compile(r"</?[a-zA-Z][a-zA-Z0-9-]*(?=[\s/>]|$)")
LIST_FENCE = re.compile(r"[ \t]*(?:(?:[-+*]|[0-9]{1,9}[.)])[ \t]+)+(?:`{3,}|~{3,})")


def _read_plan(path):
    if any(redirected(part) for part in (*path.parents, path)):
        raise ValueError("Linked plan path")
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > MAX_PLAN_BYTES:
        raise ValueError("Invalid plan file")

    def opener(name, flags):
        return os.open(name, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))

    with open(path, "rb", opener=opener) as stream:
        if not os.path.samestat(before, os.fstat(stream.fileno())):
            raise ValueError("Plan replaced")
        raw = stream.read(MAX_PLAN_BYTES + 1)
        after = path.lstat()
        if (len(raw) > MAX_PLAN_BYTES or len(raw) != after.st_size
                or not os.path.samestat(before, after) or before.st_ctime_ns != after.st_ctime_ns
                or before.st_mtime_ns != after.st_mtime_ns or after.st_nlink != 1):
            raise ValueError("Plan changed while reading")
    return raw


def _steps(raw):
    """Recognize only top-level task lines outside comments and code examples."""
    steps = {}
    fence = end_block = None
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    if "\0" in text:
        raise ValueError("Invalid plan text")
    for line in text.split("\n"):
        if fence:
            closing = re.fullmatch(r" {0,3}(`{3,}|~{3,})[ \t]*", line)
            if closing and closing[1].startswith(fence):
                fence = None
            continue
        if not end_block:
            # A list item's closing fence can look like a top-level opener.
            # This restricted reader does not track Markdown list indentation.
            if LIST_FENCE.match(line):
                raise ValueError("Nested plan fence")
            opening = re.match(r" {0,3}(`{3,}|~{3,})", line)
            if opening:
                fence = opening[1]
                continue
            # Unknown HTML containers can hide a checklist from the reader.
            # Require a fence rather than guessing where the container ends.
            stripped = line.lstrip(" \t")
            if HTML_TAG.match(stripped) and not BLOCK.match(stripped):
                raise ValueError("Unsupported HTML in plan")
            match = STEP.match(line)
            if match:
                pending = PENDING.fullmatch(line.partition("<!--")[0])
                steps[match[1]] = pending[1] if pending and match[1] not in steps else None
        # Only a block at the start of a line can hide following checklist
        # items. Reject ambiguous multiline markup in prose or code spans.
        block_line = bool(end_block or re.match(r" {0,3}<", line))
        for token in BLOCK.finditer(line):
            if end_block:
                if token[0].lower() == end_block:
                    if token[1] and not re.match(r"[ \t]*>", line[token.end():]):
                        raise ValueError("Incomplete HTML block close")
                    end_block = None
            elif token[0] == "<!--":
                end_block = "-->"
            elif token[2] and not token[1]:
                end_block = "</" + token[2].lower()
        if end_block and (not block_line or "`" in line):
            raise ValueError("Ambiguous multiline plan markup")
    if fence or end_block:
        raise ValueError("Unclosed plan block")
    return steps


def snapshot(path: Path, data: bytes):
    """Bind the plan digest to the same bytes used for routing."""
    selectors = parse_list(data)
    path = path.absolute()
    raw = _read_plan(path)
    digest = hashlib.sha256(raw).hexdigest()
    steps = _steps(raw)
    models, items, calls = {}, [], []
    for selector in selectors:
        if (not isinstance(selector, dict) or selector.keys() != SELECTOR
                or not all(isinstance(value, str) for value in selector.values())
                or not selector["prompt"].strip()):
            raise ValueError("Invalid assignment selector")
        tier = steps.get(selector["step"])
        if not tier:
            raise ValueError("Expected one pending plan step")
        profile = REVIEW_PROFILES.get(selector["role"])
        if profile:
            meta, _ = parse_agent_source(profile)
            model = claude_profile_model(meta)
        else:
            try:
                if tier not in models:
                    models[tier], _, _ = worker_model("claude", tier, Path.home())
            except RecursionError:
                raise ValueError("Invalid routing configuration") from None
            model = models[tier]
        item = dict(selector)
        prompt = item.pop("prompt")
        item.update(model=model, effort=None,
                    prompt_sha256=hashlib.sha256(prompt.encode("utf-8")).hexdigest())
        description = item["id"]
        if not item["role"].startswith("ah-plan-"):
            item["binding"] = "marked"
            description = "ah-notice:" + description
        items.append(item)
        calls.append(dict(subagent_type=item["role"], description=description,
                          prompt=prompt, model=item["model"]))
    assignments = parse_manifest(json.dumps(items, ensure_ascii=False).encode("utf-8"))

    return assignments, calls, digest


def generate(path: Path, data: bytes):
    """Return assignments, matching foreground tool inputs and a freshness check."""
    path = path.absolute()
    assignments, calls, digest = snapshot(path, data)

    def fresh():
        try:
            return hashlib.sha256(_read_plan(path)).hexdigest() == digest
        except (OSError, ValueError):
            return False

    return assignments, calls, fresh

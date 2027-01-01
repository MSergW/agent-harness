"""Opt-in Claude Code PreToolUse check for reserved and marked agents."""

import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import sys
import time


MAX_INPUT = 1024 * 1024
MARKER = "ah-notice:"
MAX_FRAME = 8192
RECEIPT = b"RECORDED\n"
SLUG = r"[a-z][a-z0-9-]{0,31}"
FIELDS = {"subagent_type", "description", "prompt", "model"}
DENIAL = {"hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": (
        "Notice status unknown. Check the terminal. Do not retry automatically."
    ),
}}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def invalid_constant(_):
    raise ValueError


def required(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return value


def frame(raw, expires):
    if len(raw) > MAX_INPUT:
        raise ValueError
    event = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                       parse_constant=invalid_constant)
    if not isinstance(event, dict) or event.get("hook_event_name") != "PreToolUse":
        raise ValueError
    tool = required(event, "tool_name")
    args = event.get("tool_input")
    if not isinstance(args, dict):
        raise ValueError
    description = args.get("description")
    marked = isinstance(description, str) and description.startswith(MARKER)
    if not marked and "subagent_type" not in args:
        return None
    role = required(args, "subagent_type")
    if not marked and (role == "ah-plan-critic" or not role.startswith("ah-plan-")):
        return None
    if (tool != "Agent" or args.keys() - {"run_in_background"} != FIELDS
            or args.get("run_in_background", False) is not False):
        raise ValueError
    assignment = required(args, "description")
    if marked:
        assignment = assignment[len(MARKER):]
    pattern = r"(?!ah-plan-)[a-zA-Z][a-zA-Z0-9_-]{0,63}" if marked else "ah-plan-" + SLUG
    model = required(args, "model")
    if (not re.fullmatch(pattern, role) or not re.fullmatch(SLUG, assignment)
            or model not in {"sonnet", "opus", "haiku"}):
        raise ValueError
    prompt = required(args, "prompt").encode("utf-8")
    request = {
        "expires": str(expires),
        "session": required(event, "session_id"),
        "cwd": required(event, "cwd"),
        "call": required(event, "tool_use_id"),
        "role": role,
        "id": assignment,
        "model": model,
        "prompt_sha256": hashlib.sha256(prompt).hexdigest(),
    }
    data = json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(data) > MAX_FRAME:
        raise ValueError
    return data


def recorded(path, data):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from notice_paths import check_address
    check_address(path)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        peer.connect(path)
        peer.sendall(data)
        peer.shutdown(socket.SHUT_WR)
        reply = b""
        while len(reply) <= len(RECEIPT):
            part = peer.recv(len(RECEIPT) + 1 - len(reply))
            if not part:
                return reply == RECEIPT
            reply += part
        return False


def expired(signum, stack):
    raise TimeoutError


def main():
    try:
        # One deadline covers stdin, the complete exchange and both EOFs.
        if os.name == "posix":
            signal.signal(signal.SIGALRM, expired)
            signal.alarm(3)
        expires = time.clock_gettime_ns(time.CLOCK_MONOTONIC) + 2_800_000_000 if os.name == "posix" else 0
        data = frame(sys.stdin.buffer.read(MAX_INPUT + 1), expires)
        if data is None:
            return
        if os.name == "posix" and len(sys.argv) == 2 and recorded(sys.argv[1], data):
            return
    except (ValueError, RecursionError, OSError, ImportError):
        pass
    finally:
        if os.name == "posix":
            signal.alarm(0)
    print(json.dumps(DENIAL))


if __name__ == "__main__":
    main()

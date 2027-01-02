"""Synchronous project notice for an observed Claude Code tool attempt."""
import json
import os
from pathlib import Path
import re
import signal
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from notice import preferred_language
from notice_fields import _unique_object, render
from notice_panel import Panel
from notice_paths import exclusive, private_base

LIMIT = 1024 * 1024
ROLES = ("Explore", "Plan", "general-purpose", "ah-plan-critic", "ah-reviewer",
         "ah-security-reviewer")
MODELS = ("opus", "sonnet", "haiku")
DIRECT = re.compile(r"""[ \t]*(?:(?P<pr>gh[ \t]+pr[ \t]+create|(?:"[^"\n]*/bin/ah"|[^\s"';&|<>]*/bin/ah)[ \t]+pr[ \t]+open)"""
                    r"""|git[ \t]+push)(?=$|[ \t\r\n;&|<>])""")
DENY = {"hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": (
        "Agent Harness could not confirm the project notice. "
        "Check the desktop, project hooks, plan and assignment history. Do not retry automatically."
    ),
}}


def notice(event, language):
    if not isinstance(event, dict) or event.get("hook_event_name") != "PreToolUse":
        raise ValueError
    tool, args = event.get("tool_name"), event.get("tool_input")
    if not isinstance(args, dict):
        raise ValueError
    ru = language == "ru"
    if tool == "Bash":
        match = DIRECT.match(args["command"])
        if not match:
            return None
        if match["pr"]:
            return ("Попытка открыть PR | Сверьте отчёт координатора до публикации."
                    if ru else "Attempt to open a PR | Check the coordinator report before publication.")
        return ("Попытка git push | Возможное обновление PR | Сверьте отчёт координатора."
                if ru else "Attempted git push | May update a PR | Check the coordinator report.")
    if tool != "Agent":
        raise ValueError

    # Only public constants may reach the desktop. Descriptions can contain
    # private task text. An omitted model need not be the parent's model.
    unknown = "нет данных" if ru else "unknown"
    role = args.get("subagent_type")
    model = args.get("model")
    role = role if role in ROLES else unknown
    model = model if model in MODELS else unknown
    if ru:
        return (f"Попытка запуска Agent | количество=1 | роль={role} | "
                f"запрошенная модель={model} | effort не подтверждён | "
                "Шаг, объём, цель, одобрение и решения по проверкам см. в отчёте координатора.")
    return (f"Agent launch attempt | count=1 | role={role} | requested model={model} | "
            "effort unverified | See coordinator report for step, scope, purpose, "
            "approval and review decisions.")


def present(line, language, event):
    base = private_base(create=True)
    with exclusive(base):
        verify = None
        if event["tool_name"] == "Agent":
            from notice_batch import claim
            project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve(strict=True)
            match = claim(base, project, event)
            if match:
                assignment, verify = match
                label = "Попытка запуска Agent" if language == "ru" else "Agent launch attempt"
                line = label + " | " + render(assignment, language)
        with tempfile.TemporaryDirectory(dir=base, prefix="attempt-") as tmp:
            panel = Panel(Path(tmp), language)
            try:
                if verify:
                    verify()
                visible = panel.show(line, time.monotonic() + 2) == "visible"
            finally:
                panel.close()
        if verify:
            verify(displayed=visible)
        return visible


def expired(*_):
    raise TimeoutError


def main():
    try:
        signal.signal(signal.SIGALRM, expired)
        signal.alarm(28)  # Leave time for cleanup and denial before Claude's 35s limit.
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError
        event = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
        language = preferred_language(None)
        line = notice(event, language)
        if line is None or present(line, language, event):
            return
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, OverflowError, ImportError):
        pass
    finally:
        signal.alarm(0)
    print(json.dumps(DENY))


if __name__ == "__main__":
    main()

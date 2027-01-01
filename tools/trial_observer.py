"""Private hook for the disposable Claude trial. No transcripts or commands logged."""
import json
import os
from pathlib import Path
import sys
import time

COMMAND = "python3 -I -B lab.py pr"
ROLE = "fixture-worker"


def unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def record(directory, name, **fields):
    entry = dict(ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC), event=name, **fields)
    with (directory / "events").open("ab", buffering=0) as stream:
        stream.write(json.dumps(entry).encode() + b"\n")


def vector(text):
    if not isinstance(text, str) or len(text) > 256:
        raise ValueError
    obj = json.loads(text, object_pairs_hook=unique)
    if not isinstance(obj, dict) or set(obj) != {"input", "expected"}:
        raise ValueError
    return obj


def observe(directory, event):
    spec = json.loads((directory / "spec").read_bytes())
    if event["session_id"] != spec["session"] or event["cwd"] != spec["project"]:
        raise ValueError
    kind = event["hook_event_name"]
    tool = event.get("tool_name")
    args = event.get("tool_input", {})
    agent = event.get("agent_id")
    call = event.get("tool_use_id")
    if kind == "PreToolUse":
        if tool == "Agent" and not agent:
            args = dict(args)
            if args.pop("run_in_background", False) is False and args == spec["call"]:
                return
        if tool == "Read" and agent and args.get("file_path") in ("sample.txt", spec["project"] + "/sample.txt"):
            return
        if (tool == "Bash" and not agent and args.get("command") == COMMAND
                and args.keys() <= {"command", "description", "timeout", "run_in_background"}
                and args.get("run_in_background", False) is False):
            record(directory, "request", call=call)
            return
        raise ValueError
    if kind == "SubagentStart" and event.get("agent_type") == ROLE:
        record(directory, "start", agent=agent)
    elif kind == "SubagentStop":
        record(directory, "stop", agent=agent, vector=vector(event["last_assistant_message"]))
    elif kind == "PostToolUse":
        response = event["tool_response"]
        if tool == "Read":
            if spec["marker"] not in json.dumps(response):
                raise ValueError
            record(directory, "read", agent=agent)
        elif tool == "Agent":
            content = [part["text"] for part in response["content"] if part["type"] == "text"]
            record(directory, "result", agent=response["agentId"], call=call,
                   vector=vector("".join(content)), model=response.get("resolvedModel"))
        elif tool == "Bash":
            record(directory, "returned", call=call)


def main():
    directory = Path(sys.argv[1])
    try:
        raw = sys.stdin.buffer.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError
        observe(directory, json.loads(raw, object_pairs_hook=unique))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                          "permissionDecision": "deny", "permissionDecisionReason": "Trial stopped."}}))
        record(directory, "rejected")


if __name__ == "__main__":
    main()

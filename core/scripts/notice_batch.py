"""One project batch. Callers hold the private directory lock through presentation."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import time

if __package__:
    from .notice_fields import _unique_object, parse_manifest
    from .notice_paths import check_directory
    from .notice_plan import _read_plan
else:
    from notice_fields import _unique_object, parse_manifest
    from notice_paths import check_directory
    from notice_plan import _read_plan


MARKER = "ah-work:"
_MAX_BYTES = 256 * 1024
_FIELDS = {"project", "plan", "digest", "token", "created", "ttl", "items", "session", "spent"}
_COORDINATOR_FIELDS = _FIELDS | {"coordinator", "displayed"}
_INPUT = {"subagent_type", "description", "prompt", "model"}


def _hash(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing notice input")
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _path(base, project):
    check_directory(base, os.geteuid())
    # Case and Unicode spellings can alias one directory on macOS.
    info = project.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("Invalid project")
    return base / ("batch-" + _hash(f"{info.st_dev}:{info.st_ino}") + ".json")


def _same_project(project, value):
    if not isinstance(value, str) or not Path(value).is_absolute():
        return False
    try:
        return project.samefile(value)
    except OSError:
        return False


def _encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _write(path, state):
    data = _encode(state)
    if len(data) > _MAX_BYTES:
        raise ValueError("Notice batch too large")
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def _digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def _validate(state, project):
    if (not isinstance(state, dict) or state.keys() not in (_FIELDS, _COORDINATOR_FIELDS)
            or not _same_project(project, state["project"]) or not isinstance(state["plan"], str)
            or not _digest(state["digest"]) or not isinstance(state["token"], str)
            or not re.fullmatch("[0-9a-f]{32}", state["token"])
            or type(state["created"]) is not int or type(state["ttl"]) is not int
            or not 1 <= state["ttl"] <= 3600):
        raise ValueError("Invalid notice batch")
    plan = Path(state["plan"])
    if not plan.is_absolute() or Path(state["project"]) not in plan.parents or ".." in plan.parts:
        raise ValueError("Expected a plan inside the project")
    items = parse_manifest(_encode(state["items"]))
    spent = state["spent"]
    if (not isinstance(spent, dict) or not spent.keys() <= items.keys()
            or not all(map(_digest, spent.values())) or len(set(spent.values())) != len(spent)
            or not (_digest(state["session"]) if spent else state["session"] is None)):
        raise ValueError("Invalid notice reservations")

    if "coordinator" in state:
        displayed = state["displayed"]
        if (state["coordinator"] is not True or not isinstance(displayed, dict)
                or not displayed.items() <= spent.items()):
            raise ValueError("Invalid notice receipts")
    return items


def _check_age(state):
    if not 0 <= time.time_ns() - state["created"] < state["ttl"] * 10**9:
        raise ValueError("Stale notice batch")


def _verify(state):
    try:
        digest = hashlib.sha256(_read_plan(Path(state["plan"]))).hexdigest()
    except OSError:
        raise ValueError("Plan unavailable") from None
    if digest != state["digest"]:
        raise ValueError("Stale notice batch")
    _check_age(state)


def arm(base, project, plan, digest, assignments, ttl, *, coordinator=False):
    path = _path(base, project)
    try:
        path.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("Clear the existing notice batch first")
    state = dict(project=str(project), plan=str(plan), digest=digest, token=secrets.token_hex(16),
                 created=time.time_ns(), ttl=ttl, items=list(assignments.values()), session=None, spent={})
    if coordinator:
        state.update(coordinator=coordinator, displayed={})
    _validate(state, project)
    _verify(state)
    _write(path, state)
    return state["token"]


def clear(base, project):
    _path(base, project).unlink(missing_ok=True)


def _unchanged(path, info):
    after = path.lstat()
    if not os.path.samestat(info, after) or info.st_ctime_ns != after.st_ctime_ns:
        raise ValueError("Notice batch replaced")


def _load(path, info):
    if (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_size > _MAX_BYTES):
        raise ValueError("Unsafe notice batch")
    # Use the same regular-file, link and replacement checks as the plan.
    try:
        data = _read_plan(path)
        _unchanged(path, info)
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)
    except (OSError, RecursionError):
        raise ValueError("Unreadable notice batch") from None


def finish(base, project, token):
    """Release a completed coordinator batch after the caller has checked results."""
    path = _path(base, project)
    try:
        info = path.lstat()
    except FileNotFoundError:
        raise ValueError("Missing notice batch") from None
    state = _load(path, info)
    items = _validate(state, project)
    # Workers may have updated the plan since the last visible window.
    _check_age(state)
    if (not state.get("coordinator") or token != state["token"]
            or state["displayed"].keys() != items.keys()):
        raise ValueError("Incomplete or mismatched coordinator batch")
    _unchanged(path, info)
    path.unlink()


def claim(base, project, event):
    """Reserve both IDs before any window, including a failed or interrupted one."""
    path = _path(base, project)
    args = event.get("tool_input") if isinstance(event, dict) else None
    if not isinstance(args, dict):
        raise ValueError("Invalid notice event")
    description = args.get("description")
    try:
        info = path.lstat()
    except FileNotFoundError:
        if isinstance(description, str) and description.startswith(MARKER):
            raise ValueError("Missing notice batch") from None
        return None
    state = _load(path, info)
    items = _validate(state, project)
    _verify(state)
    prefix = MARKER + state["token"] + ":"
    if (event.get("hook_event_name") != "PreToolUse" or event.get("tool_name") != "Agent"
            or not _same_project(project, event.get("cwd")) or not isinstance(description, str)
            or not description.startswith(prefix) or args.keys() - {"run_in_background"} != _INPUT
            or args.get("run_in_background", False) is not False):
        raise ValueError("Unexpected notice event")
    session, call = _hash(event.get("session_id")), _hash(event.get("tool_use_id"))
    key = description[len(prefix):]
    item = items.get(key)
    if (not item or key in state["spent"] or call in state["spent"].values()
            or state["session"] not in (None, session) or args["subagent_type"] != item["role"]
            or args["model"] != item["model"] or _hash(args["prompt"]) != item["prompt_sha256"]):
        raise ValueError("Notice mismatch or replay")
    state["session"] = session
    state["spent"][key] = call
    _unchanged(path, info)
    _write(path, state)
    reserved = path.lstat()

    def verify(*, displayed=False):
        _verify(state)
        _unchanged(path, reserved)
        if displayed and state.get("coordinator"):
            state["displayed"][key] = call
            _write(path, state)

    return item, verify

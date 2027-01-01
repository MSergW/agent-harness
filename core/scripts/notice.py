"""Report a pending PR action or receive planned Claude Code calls."""
import argparse
import json
import os
from pathlib import Path
import select
import shlex
import socket
import sys
import tempfile
import time
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from language import read_language
from notice_paths import exclusive, private_base
from notice_fields import MAX_BYTES, parse_manifest, render

HOOK = HERE.parent / "hooks" / "notice.py"
WIRE = {"session", "cwd", "call", "role", "id", "model", "prompt_sha256", "expires"}


def settings(address):
    # Pin the dispatcher in Claude's temporary settings. A mid-session rollback
    # must not silently restore a dispatcher that ignores marked calls.
    source = HOOK.read_text(encoding="utf-8")
    if '\nMARKER = "ah-notice:"\n' not in source:
        raise ValueError("incompatible notice hook")
    script = f"__file__ = {str(HOOK)!r}\n" + source
    compile(script, str(HOOK), "exec")
    command = shlex.join([sys.executable, "-I", "-B", "-X", "utf8", "-c", script, str(address)])
    handler = {"type": "command", "command": command, "timeout": 8}
    return {"hooks": {"PreToolUse": [{"matcher": "^Agent$", "hooks": [handler]}]}}


def unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate key")
    return values


def remaining(deadline):
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise TimeoutError
    return seconds


def receive(conn, deadline):
    data = bytearray()
    while len(data) <= 8192:
        conn.settimeout(remaining(deadline))
        chunk = conn.recv(8193 - len(data))
        if not chunk:
            break
        data.extend(chunk)
    if len(data) > 8192 or data.count(b"\n") != 1 or not data.endswith(b"\n"):
        raise ValueError("bad frame")
    request = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(request, dict) or request.keys() != WIRE or not all(
        isinstance(value, str) and value for value in request.values()
    ):
        raise ValueError("bad request")
    return request


def write_line(fd, line, deadline):
    # Bound backpressure independently of the client's hook timeout.
    data = (line + "\n").encode("utf-8")
    blocking = os.get_blocking(fd)
    os.set_blocking(fd, False)
    try:
        while data:
            if not select.select([], [fd], [], remaining(deadline))[1]:
                raise TimeoutError
            try:
                written = os.write(fd, data)
            except BlockingIOError:
                continue
            if not written:
                raise OSError
            data = data[written:]
    finally:
        os.set_blocking(fd, blocking)


def diagnostic(message):
    # stderr may share a blocked pipe with stdout. Never hold the session open
    # waiting for a warning to drain.
    try:
        write_line(sys.stderr.fileno(), message, time.monotonic() + 0.1)
    except (OSError, ValueError):
        pass


def display(panel, key, line, end):
    if panel:
        budget = min(end - 0.15, time.monotonic() + 0.65)
        result = panel.show(line, budget) if budget > time.monotonic() else "queue"
        status = "visible" if result == "visible" else "fallback reason=" + result
        diagnostic(f"id={key} terminal=written panel={status}")


def emit_pr(item, language, panel=None):
    """Return only after emission. The caller still owns publication and freshness."""
    from notice_pr import render_pr
    line = render_pr(item, language)
    write_line(sys.stdout.fileno(), line, time.monotonic() + 1)
    display(panel, "pr-" + item["action"], line, time.monotonic() + 1)


def serve(listener, assignments, session, project, language, deadline, fresh=None, panel=None,
          on_emit=None):
    # Serial intake reserves the ID and call together, even across a lost response.
    calls = set()
    failed = False
    while assignments:
        try:
            listener.settimeout(remaining(deadline))
            conn, _ = listener.accept()
        except (socket.timeout, TimeoutError):
            diagnostic("Notice session expired with unused assignments.")
            return 1
        with conn:
            phase = "validation"
            try:
                request = receive(conn, min(deadline, time.monotonic() + 0.75))
                # Count queueing against the hook alarm. Leave time to send EOF.
                # On macOS Python 3.9 monotonic() has a process-local origin.
                left = int(request["expires"]) - time.clock_gettime_ns(time.CLOCK_MONOTONIC)
                end = min(deadline, time.monotonic() + left / 1e9)
                item = assignments.get(request["id"])
                if (request["session"] != session or request["cwd"] != project
                        or request["call"] in calls or not request["call"].strip() or not item
                        or any(request[k] != item[k] for k in ("role", "model", "prompt_sha256"))):
                    raise ValueError("mismatch")
                if fresh and not fresh():
                    diagnostic("Plan changed or unavailable. Stop and recheck the assignments.")
                    return 1
                line = render(item, language)
                remaining(end)
                del assignments[item["id"]]
                calls.add(request["call"])
                phase = "emission"
                write_line(sys.stdout.fileno(), line, min(end, time.monotonic() + 1))
                phase = "receipt"
                display(panel, item["id"], line, end)
                if on_emit:
                    on_emit(request["call"])
                conn.settimeout(remaining(end))
                conn.sendall(b"RECORDED\n")
                conn.shutdown(socket.SHUT_WR)
            except (OSError, ValueError, RecursionError, OverflowError):
                failed = True
                warning = {
                    "validation": "Request rejected before emission.",
                    "emission": "Emission incomplete or unknown. Do not retry.",
                    "receipt": "Notice written. Receipt unknown. Do not retry.",
                }
                prefix = "" if phase == "validation" else f"id={item['id']} "
                diagnostic(prefix + warning[phase])
                # Closing without a complete receipt makes the hook deny.
    return int(failed)


def preferred_language(language):
    if language:
        return language
    prefs = read_language()
    notes = (prefs.get("notes") or prefs.get("reply", "")).lower().split("-")[0].split("_")[0]
    return "ru" if notes in ("ru", "russian", "русский") else "en"


def report_pr(data, language, window):
    from notice_pr import parse_pr
    item = parse_pr(data)
    try:
        if window:
            from notice_panel import Panel
            with tempfile.TemporaryDirectory(prefix="s-", dir=private_base(create=True)) as tmp:
                panel = Panel(Path(tmp), language)
                try:
                    emit_pr(item, language, panel)
                finally:
                    panel.close()
        else:
            emit_pr(item, language)
    except OSError:
        diagnostic("PR notice emission incomplete or unknown. Stop. Do not retry automatically.")
        return 1
    return 0


def worker_rows(data, args):
    """Turn coordinator-authored briefs into selectors. Never interpret plan prose."""
    if len(data) > MAX_BYTES:
        raise ValueError
    rows = data.decode("utf-8").replace("\r\n", "\n").removesuffix("\n").split("\n")
    if not 1 <= len(rows) <= 128:
        raise ValueError
    items = []
    for index, row in enumerate(rows, 1):
        if not row.isprintable():
            raise ValueError
        role, scope, purpose, prompt = (part.strip() for part in row.split("|", 3))
        if not prompt:
            raise ValueError
        items.append(dict(id=f"worker-{index}", role=role, scope=scope, purpose=purpose,
                          prompt=prompt, step=args.prepare_step, approval="owner-approved",
                          outside=args.outside, plan_attack=args.plan_attack,
                          second_opinion=args.second_opinion))
    return json.dumps(items, ensure_ascii=False).encode("utf-8")


def project_calls(base, project, plan, data, ttl, *, coordinator=False):
    from install import _notice_group
    from notice_batch import MARKER, arm
    from notice_plan import _read_plan, snapshot

    # Check the on-disk registration only. Client policy may still skip hooks.
    settings_path = project / ".claude/settings.local.json"
    settings = json.loads(_read_plan(settings_path).decode("utf-8"), object_pairs_hook=unique)
    groups = settings["hooks"]["PreToolUse"]
    if (not isinstance(groups, list) or groups.count(_notice_group()) != 1
            or settings.get("disableAllHooks", False) is not False):
        raise ValueError
    if coordinator:
        from install import _coordinate_group
        starts = settings["hooks"]["SessionStart"]
        if not isinstance(starts, list) or starts.count(_coordinate_group()) != 1:
            raise ValueError
    plan = plan.absolute()
    if project not in plan.parents or ".." in plan.parts:
        raise ValueError
    assignments, calls, digest = snapshot(plan, data)
    token = arm(base, project, plan, digest, assignments, ttl, coordinator=coordinator)
    for key, call in zip(assignments, calls):
        call["description"] = f"{MARKER}{token}:{key}"
    return dict(calls=calls, finish_token=token) if coordinator else calls


def project_command(args):
    from notice_batch import clear
    try:
        project = Path.cwd().resolve(strict=True)
        base = private_base(create=True)
        if args.finish_batch is not None:
            from notice_batch import finish
            with exclusive(base, wait=False):
                finish(base, project, args.finish_batch)
            print("Coordinator batch finished.")
            return 0
        if args.clear_project:
            with exclusive(base, wait=False):
                clear(base, project)
            return 0
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
        preparing = args.prepare_step is not None
        if preparing:
            data = worker_rows(data, args)
        ttl = args.timeout or 300
        with exclusive(base, wait=False):
            calls = project_calls(base, project, args.plan, data, ttl, coordinator=preparing)
        if preparing:
            print(json.dumps(calls, ensure_ascii=False))
            return 0
        print(f"Project-wide Agent restriction active. Calls expire in {ttl}s. "
              "Use a fresh Claude session. Check history before recovery. "
              "Run ah notice claude --clear-project even after expiry.", file=sys.stderr)
        print(json.dumps(calls))
        return 0
    except BlockingIOError:
        diagnostic("Notice window busy. Wait until it closes and check project state.")
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, OverflowError):
        diagnostic("Project notice operation failed. Check project hooks, plan, assignments and "
                   "existing batch. Stop. Inspect history and wait for windows to close before owner recovery with --clear-project.")
    return 2


class Once(argparse.Action):
    """Refuse conflicting declarations instead of quietly using the last one."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"provide {option_string} only once")
        setattr(namespace, self.dest, values)


def main():
    parser = argparse.ArgumentParser(prog="ah notice", description=__doc__, allow_abbrev=False)
    parser.add_argument("client", choices=["claude", "pr"])
    parser.add_argument("--plan", type=Path, action=Once, help="Use a pending Markdown plan step")
    parser.add_argument("--preview", action="store_true", help="Print private Agent inputs including prompts and exit")
    parser.add_argument("--panel", action="store_true", help="Also request a macOS notice window")
    parser.add_argument("--language", choices=["en", "ru"])
    parser.add_argument("--timeout", type=int, help="Claude session lifetime in seconds (1..3600, default 300)")
    project = parser.add_mutually_exclusive_group()
    project.add_argument("--arm-project", action="store_true",
                         help="Restrict project Agent calls to this plan until --clear-project (macOS)")
    project.add_argument("--clear-project", action="store_true", help="Remove this project's assignments")
    project.add_argument("--prepare-step", metavar="ID", action=Once, help="Prepare coordinator worker lines for this step")
    project.add_argument("--finish-batch", metavar="TOKEN", action=Once, help="Finish this coordinator batch after checking results")
    parser.add_argument("--results-checked", action="store_true")
    parser.add_argument("--owner-approved", action="store_true")
    for flag in ("--outside", "--plan-attack", "--second-opinion"):
        parser.add_argument(flag, metavar="STATE", action=Once)
    args = parser.parse_args()
    if os.name != "posix" or not hasattr(socket, "AF_UNIX"):
        parser.error("notice requires POSIX Unix sockets")
    if args.client == "pr" and (args.plan or args.preview or args.timeout is not None):
        parser.error("--plan, --preview and --timeout are Claude session options")
    if args.timeout is not None and not 1 <= args.timeout <= 3600:
        parser.error("timeout must be 1..3600 seconds")
    preparing = args.prepare_step is not None
    finishing = args.finish_batch is not None
    decisions = (args.outside, args.plan_attack, args.second_opinion)
    if preparing:
        if not args.owner_approved or not all(decisions):
            parser.error("--prepare-step requires --owner-approved and all three decision states")
    elif args.owner_approved or any(value is not None for value in decisions):
        parser.error("approval and review flags require --prepare-step")
    if args.results_checked != finishing:
        parser.error("--finish-batch and --results-checked must be used together")
    if args.arm_project or args.clear_project or preparing or finishing:
        if (args.client != "claude" or args.preview or args.panel or args.language
                or ((args.clear_project or finishing) and (args.plan or args.timeout is not None))):
            parser.error("project options require claude and cannot combine with session options")
        if (args.arm_project or preparing) and (sys.platform != "darwin" or not args.plan or sys.stdin.isatty()):
            parser.error("project preparation requires macOS, --plan and assignments on stdin")
        return project_command(args)
    if sys.stdin.isatty():
        parser.error("provide notice JSON on stdin")
    try:
        if args.preview and (not args.plan or args.panel):
            parser.error("--preview requires --plan without --panel")
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
        if args.client == "pr":
            return report_pr(data, preferred_language(args.language), args.panel)
        fresh = None
        if args.plan:
            from notice_plan import generate
            assignments, calls, fresh = generate(args.plan, data)
            if args.preview:
                print(json.dumps(calls))
                return 0
            del calls
        else:
            assignments = parse_manifest(data)
        del data
        project = str(Path.cwd().resolve())
        session = str(uuid.uuid4())
        language = preferred_language(args.language)
        # A short private path avoids the small Unix socket path limit on macOS.
        with tempfile.TemporaryDirectory(prefix="s-", dir=private_base(create=True)) as tmp:
            root = Path(tmp).resolve()
            address = root / "notify.sock"
            path = root / "settings.json"
            with socket.socket(socket.AF_UNIX) as listener:
                listener.bind(str(address))
                address.chmod(0o600)
                listener.listen(32)
                path.write_text(json.dumps(settings(address)), encoding="utf-8")
                path.chmod(0o600)
                panel = None
                if args.panel:
                    from notice_panel import Panel
                    panel = Panel(root, language)
                try:
                    deadline = time.monotonic() + (args.timeout or 300)
                    write_line(sys.stderr.fileno(), json.dumps({"session_id": session, "settings": str(path)}),
                               min(deadline, time.monotonic() + 1))
                    return serve(listener, assignments, session, project, language, deadline, fresh, panel)
                finally:
                    listener.close()
                    if panel:
                        panel.close()
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, SyntaxError):
        diagnostic("Cannot start or continue notice session. Check manifest, project and output.")
        return 2


if __name__ == "__main__":
    sys.exit(main())

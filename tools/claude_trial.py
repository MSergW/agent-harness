"""Run one guided interactive Claude trial in an empty, already trusted project."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import select
import shlex
import signal
import socket
import subprocess as sp
import sys
import tempfile
import threading
import time
import uuid

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS.parent / "core/scripts")]
from notice import diagnostic, emit_pr, serve, settings
from notice_panel import Panel
from notice_paths import check_directory, private_base
from notice_plan import generate
from trial_git import publish
from trial_observer import COMMAND, ROLE, record

# The only permitted client-side shell request. Git and notices run in the
# controller outside Bash capture. This stub has no publication capability.
STUB = """from pathlib import Path
import sys, time
if sys.argv[1:] != ['pr']:
    sys.exit(2)
root = Path(PRIVATE_ROOT)
(root / 'request').touch(exist_ok=False)
for _ in range(300):
    if (root / 'done').exists():
        print('Local PR simulation completed.')
        sys.exit(0)
    time.sleep(.05)
sys.exit(1)
"""
PLAN = "- [ ] 1. [deep] Produce one whitespace trimming test vector.\n"
PROMPT = ('Read sample.txt once with Read. Reply only with a JSON object with keys input and expected. '
          'input is the text without its newline, keeping both leading and trailing spaces. '
          'expected is the trimmed text. No markdown.')


def assignment(project, language):
    ru = language == "ru"
    item = dict(id="trim", step="1", scope="cases.json", role=ROLE, prompt=PROMPT,
                purpose="Подготовить данные для теста пробелов" if ru else "Prepare a whitespace test vector",
                approval="owner-approved", outside="declined", plan_attack="completed", second_opinion="declined")
    assignments, calls, fresh = generate(project / "work.md", json.dumps([item]).encode())
    return assignments, calls[0], fresh


def configure(root, project, session, call, marker):
    spec = dict(session=session, project=str(project), call=call, marker=marker)
    (root / "spec").write_text(json.dumps(spec))
    config = settings(root / "notify.sock")
    watcher = shlex.join([sys.executable, "-I", "-B", str(TOOLS / "trial_observer.py"), str(root)])
    for name in ("PreToolUse", "PostToolUse", "SubagentStart", "SubagentStop"):
        matcher = ROLE if name.startswith("Subagent") else "^(Agent|Read|Bash)$"
        config["hooks"].setdefault(name, []).append(
            {"matcher": matcher, "hooks": [{"type": "command", "command": watcher, "timeout": 5}]})
    path = root / "settings.json"
    path.write_text(json.dumps(config))
    return path


def proof(rows, marker):
    if [r["event"] for r in rows] != ["notice", "start", "read", "stop", "result", "request"]:
        raise ValueError("Missing or repeated trial events")
    notice, start, read, stop, result, request = rows
    if (not all(a["ns"] < b["ns"] for a, b in zip(rows, rows[1:]))
            or not start["agent"] or any(r["agent"] != start["agent"] for r in (read, stop, result))
            or result["call"] != notice["call"] or not request["call"] or notice["call"] == request["call"]
            or stop["vector"] != result["vector"]
            or result["vector"] != {"input": "  " + marker + "  ", "expected": marker}):
        raise ValueError("Unverified worker")
    return result["vector"]


def client(path, session, call):
    profiles = {ROLE: dict(description="Generate test data", tools=["Read"], model=call["model"],
                           prompt="Return the requested JSON only. Never invoke shell tools.")}
    instruction = ("This is an approved offline lab. Use only these two calls in sequence. "
                   "First call foreground Agent with exactly " + json.dumps(call) +
                   ". Copy the fields verbatim. After the worker returns the JSON, run Bash exactly: "
                   + COMMAND + ". No other actions or retries. Stop on failure.")
    return ["claude", "--restricted", "--strict-mcp-config", "--settings", str(path),
            "--session-id", session, "--agents", json.dumps(profiles), "--tools", "Agent,Read,Bash",
            "--allowedTools", "Agent(" + ROLE + ")", "Read(./sample.txt)", "Bash(" + COMMAND + ")",
            "--permission-mode", "dontAsk", "--model", "claude-opus-5-6", "--effort", "medium", instruction]


def history(root):
    data = (root / "events").read_bytes()
    return [json.loads(line) for line in data.splitlines(keepends=True) if line.endswith(b"\n")]


def publish_trial(root, action, language, panel, rows, marker, fresh):
    vector = proof(rows, marker)
    git_root = root / "git"
    git_root.mkdir()
    before = ["review", "check"]
    push = ["push-start", "push"]
    if action == "open":
        before.extend([*push, "readback"])
        after = ["open-start", "open"]
    else:
        after = [*push, "update", "readback"]

    def verify(expected):
        events = history(root)
        if (not fresh() or events[:len(rows)] != rows
                or [r["event"] for r in events[len(rows):]] != expected):
            raise ValueError("Stale trial")

    def emit(item):
        verify(before)
        try:
            emit_pr(item, language, panel)
        except OSError:
            diagnostic("PR notice emission incomplete or unknown. Publication stopped.")
            raise
        verify(before)
        record(root, "pr-notice")

    def milestone(name):
        if name == after[0]:
            verify([*before, "pr-notice"])
        record(root, name)

    result = publish(git_root, action, marker, vector, emit, milestone)
    expected = [*before, "pr-notice", *after]
    verify(expected)
    return result, [*expected, "returned"]


def drive(root, project, action, language, panel, owned):
    session = str(uuid.uuid4())
    marker = secrets.token_hex(8)
    stub = STUB.replace("PRIVATE_ROOT", repr(str(root)))
    for name, body in (("sample.txt", "  " + marker + "  \n"), ("work.md", PLAN), ("lab.py", stub)):
        with (project / name).open("x", encoding="utf-8") as file:
            file.write(body)
            owned[project / name] = (os.fstat(file.fileno()), body.encode())
    assignments, call, fresh = assignment(project, language)
    path = configure(root, project, session, call, marker)
    (root / "events").touch()
    deadline = time.monotonic() + 150
    with socket.socket(socket.AF_UNIX) as listener:
        address = root / "notify.sock"
        listener.bind(str(address))
        address.chmod(0o600)
        listener.listen(1)
        with interactive(client(path, session, call), project) as running:
            def wait_for(condition):
                while True:
                    if time.monotonic() >= deadline or not running() or any(
                            r["event"] == "rejected" for r in history(root)):
                        raise ValueError("Client stopped")
                    if condition():
                        return
                    time.sleep(.05)

            wait_for(lambda: select.select([listener], [], [], 0)[0])
            if serve(listener, assignments, session, str(project), language, min(deadline, time.monotonic() + 4),
                     fresh, panel, lambda key: record(root, "notice", call=key)):
                raise ValueError("No Agent receipt")
            listener.close()
            wait_for(lambda: (root / "request").exists())
            rows = history(root)
            result, suffix = publish_trial(root, action, language, panel, rows, marker, fresh)
            (root / "done").touch(exist_ok=False)
            wait_for(lambda: any(r["event"] == "returned" for r in history(root)))
        final = history(root)
        if (not fresh() or final[:len(rows)] != rows
                or [r["event"] for r in final[len(rows):]] != suffix
                or final[-1]["call"] != rows[-1]["call"]):
            raise ValueError("Unexpected shell result")
        return result


@contextmanager
def interactive(command, project):
    """Provide a real controlling terminal without replaying client output to the owner."""
    import fcntl
    import pty
    import struct
    import termios

    pid, fd = pty.fork()
    if not pid:
        try:
            os.chdir(project)
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 160, 0, 0))
            os.environ.update(TERM="xterm-256color", CLAUDE_CODE_DISABLE_BACKGROUND_TASKS="1")
            os.execvp(command[0], command)
        finally:
            os._exit(127)
    stopped = threading.Event()

    def drain():
        tail = b""
        try:
            while not stopped.is_set():
                if select.select([fd], [], [], .2)[0]:
                    chunk = os.read(fd, 65536)
                    if not chunk:
                        break
                    tail = (tail + chunk.lower())[-8192:]
                    if b"trust this folder" in tail or b"login required" in tail:
                        diagnostic("Trial needs an already trusted empty folder and CLI login.")
                        break
        except OSError:
            pass
        finally:
            stopped.set()

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        yield lambda: not stopped.is_set()
    finally:
        stopped.set()
        reader.join(1)
        os.close(fd)
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        for _ in range(40):
            if os.waitpid(pid, os.WNOHANG)[0]:
                break
            time.sleep(.05)
        else:
            os.killpg(pid, signal.SIGKILL)
            os.waitpid(pid, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True, help="Spend CLI quota on one real worker")
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--action", required=True, choices=["open", "update"])
    parser.add_argument("--language", choices=["ru", "en"], default="en")
    parser.add_argument("--panel", action="store_true")
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    if os.name != "posix" or not project.is_dir() or any(project.iterdir()):
        parser.error("Use an empty disposable POSIX project")
    try:
        check_directory(project, os.geteuid())
    except ValueError:
        parser.error("Use an owner-only project with mode 0700")
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="s-", dir=private_base(create=True)) as tmp:
        root = Path(tmp)
        panel = Panel(root, args.language) if args.panel else None
        owned = {}
        try:
            result = drive(root, project, args.action, args.language, panel, owned)
            diagnostic(json.dumps(dict(simulated=args.action, **result)))
            return 0
        except (ValueError, KeyError, OSError, RuntimeError, sp.SubprocessError):
            diagnostic("Trial incomplete. Check events. Do not retry automatically.")
            return 1
        finally:
            if (root / "events").exists():
                for row in history(root):
                    diagnostic(json.dumps({k: row[k] for k in ("ns", "event")}))
            if panel:
                panel.close()
            for path, (info, body) in owned.items():
                if path.exists() and os.path.samestat(info, path.lstat()) and path.read_bytes() == body:
                    path.unlink()


if __name__ == "__main__":
    sys.exit(main())

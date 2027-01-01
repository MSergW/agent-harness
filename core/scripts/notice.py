"""One foreground receiver for an explicitly selected Claude Code session."""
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
from notice_paths import private_base
from notice_fields import MAX_BYTES, parse_manifest, render

HOOK = HERE.parent / "hooks" / "notice.py"
WIRE = {"session", "cwd", "call", "role", "id", "model", "prompt_sha256"}


def settings(address):
    command = shlex.join([sys.executable, "-I", "-B", "-X", "utf8", str(HOOK), str(address)])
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


def serve(listener, assignments, session, project, language, deadline):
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
                item = assignments.get(request["id"])
                if (request["session"] != session or request["cwd"] != project
                        or request["call"] in calls or not request["call"].strip() or not item
                        or any(request[k] != item[k] for k in ("role", "model", "prompt_sha256"))):
                    raise ValueError("mismatch")
                line = render(item, language)
                del assignments[item["id"]]
                calls.add(request["call"])
                phase = "emission"
                write_line(sys.stdout.fileno(), line, min(deadline, time.monotonic() + 1))
                phase = "receipt"
                conn.settimeout(remaining(deadline))
                conn.sendall(b"RECORDED\n")
                conn.shutdown(socket.SHUT_WR)
            except (OSError, ValueError, RecursionError):
                failed = True
                warning = {
                    "validation": "Request rejected before emission.",
                    "emission": "Emission incomplete or unknown. Do not retry.",
                    "receipt": "Notice written. Receipt unknown. Do not retry.",
                }
                diagnostic(warning[phase])
                # Closing without a complete receipt makes the hook deny.
    return int(failed)


def main():
    parser = argparse.ArgumentParser(prog="ah notice", description=__doc__)
    parser.add_argument("client", choices=["claude"])
    parser.add_argument("--language", choices=["en", "ru"])
    parser.add_argument("--timeout", type=int, default=300, help="Session lifetime in seconds (1..3600)")
    args = parser.parse_args()
    if os.name != "posix" or not hasattr(socket, "AF_UNIX"):
        parser.error("notice requires POSIX Unix sockets")
    if not 1 <= args.timeout <= 3600:
        parser.error("timeout must be 1..3600 seconds")
    if sys.stdin.isatty():
        parser.error("provide a JSON assignment list on stdin")
    try:
        assignments = parse_manifest(sys.stdin.buffer.read(MAX_BYTES + 1))
        project = str(Path.cwd().resolve())
        session = str(uuid.uuid4())
        prefs = read_language()
        notes = (prefs.get("notes") or prefs.get("reply", "")).lower().split("-")[0].split("_")[0]
        language = args.language or ("ru" if notes in ("ru", "russian", "русский") else "en")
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
                deadline = time.monotonic() + args.timeout
                write_line(sys.stderr.fileno(), json.dumps({"session_id": session, "settings": str(path)}),
                           min(deadline, time.monotonic() + 1))
                return serve(listener, assignments, session, project, language, deadline)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError):
        diagnostic("Cannot start or continue notice session. Check manifest, project and output.")
        return 2


if __name__ == "__main__":
    sys.exit(main())

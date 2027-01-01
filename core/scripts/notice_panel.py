"""Optional per-session macOS display for already formatted public notices."""
import os
from pathlib import Path
import select
import subprocess as sp
import sys
import time


SOURCE = Path(__file__).resolve().parents[1] / "hooks" / "NoticePanel.m"
GRACE = 6.0


def _build(root, env):
    # Check for developer tools before invoking the macOS compiler shim.
    options = dict(cwd=root, env=env, stdin=sp.DEVNULL, stdout=sp.DEVNULL,
                   stderr=sp.DEVNULL, check=True)
    sp.run(["/usr/bin/xcode-select", "-p"], timeout=2, **options)
    binary = root / "NoticePanel"
    sp.run(["/usr/bin/clang", "-fobjc-arc", "-framework", "AppKit",
            "-framework", "QuartzCore", str(SOURCE), "-o", str(binary)],
           timeout=10, **options)
    return binary


def _wait(readers, writers, deadline):
    left = deadline - time.monotonic()
    if left > 0:
        readable, writable, _ = select.select(readers, writers, [], left)
        if readable or writable:
            return
    raise TimeoutError


class Panel:
    """One trusted helper in the receiver's private directory, used serially."""

    def __init__(self, root: Path, language: str):
        self._process = None
        self._until = 0
        self._reason = "unsupported"
        if sys.platform != "darwin":
            return
        env = {"PATH": "/usr/bin:/bin", "HOME": str(root), "TMPDIR": str(root)}
        try:
            self._reason = "compiler"
            binary = _build(root, env)
            self._reason = "startup"
            self._process = sp.Popen([str(binary), language], cwd=root, env=env, bufsize=0,
                                     stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL)
            for stream in (self._process.stdin, self._process.stdout):
                os.set_blocking(stream.fileno(), False)
            if self._read(time.monotonic() + 3) != b"ready\n":
                raise ValueError
            self._reason = None
        except (OSError, ValueError, EOFError, sp.SubprocessError):
            self._disable(self._reason)
        except KeyboardInterrupt:
            self.close()
            raise

    def _read(self, deadline):
        reply = bytearray()
        stream = self._process.stdout
        while len(reply) < 32:
            _wait([stream], [], deadline)
            part = os.read(stream.fileno(), 32)
            if not part:
                raise EOFError
            reply.extend(part)
            if b"\n" in reply:
                return bytes(reply)
        raise ValueError

    def _disable(self, reason):
        self._reason = reason
        if self._process:
            try:
                self._process.kill()
            except OSError:
                pass
        self._until = 0
        return reason

    def show(self, line: str, deadline: float) -> str:
        if self._reason:
            return self._reason
        try:
            data = (line + "\n").encode("utf-8")
            stream = self._process.stdin
            while data:
                _wait([], [stream], deadline)
                sent = os.write(stream.fileno(), data)
                if not sent:
                    raise OSError
                data = data[sent:]
            reply = self._read(deadline)
            if time.monotonic() >= deadline:
                raise TimeoutError
            if reply == b"hidden\n":
                return "hidden"
            if reply != b"visible\n":
                raise ValueError
            self._until = time.monotonic() + GRACE
            return "visible"
        except TimeoutError:
            return self._disable("timeout")
        except (OSError, ValueError, EOFError):
            return self._disable("failed")

    def close(self):
        process = self._process
        if not process:
            return
        try:
            # Keep the last notice readable after the transport reply.
            left = self._until - time.monotonic()
            if left > 0:
                try:
                    process.wait(timeout=left)
                except sp.TimeoutExpired:
                    pass
            process.stdin.close()
            process.wait(timeout=0.3)
        except (OSError, sp.TimeoutExpired):
            pass
        finally:
            self._disable("closed")
            process.stdin.close()
            process.stdout.close()
            try:
                process.wait(timeout=0.3)
            except (OSError, sp.TimeoutExpired):
                pass
            self._process = None

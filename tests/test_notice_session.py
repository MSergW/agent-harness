"""Cross-process contract for the optional Claude notice receiver."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shlex
import socket
import subprocess as sp
import tempfile
import time
import unittest

from cli_support import ah_args
from core.scripts.notice_paths import check_directory, check_address

PROMPT = "Read the sample. Reply with its value."


def item(key):
    return dict(id=key, step="2a", scope="sample.txt", purpose="Verify sample",
                role="ah-plan-reader", model="opus", effort=None,
                prompt_sha256=hashlib.sha256(PROMPT.encode()).hexdigest(),
                approval="owner-approved", outside="declined",
                plan_attack="completed", second_opinion="unanswered")


@unittest.skipUnless(os.name == "posix" and hasattr(socket, "AF_UNIX"), "POSIX session adapter")
class Session(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name).resolve()

    def start(self, *ids, seconds=15, output=sp.PIPE, language="en", env=None):
        options = ["--language", language] if language else []
        self.proc = sp.Popen(ah_args("notice", "claude", *options, "--timeout", str(seconds)),
                             cwd=self.cwd, stdin=sp.PIPE, stdout=output, env=env,
                             stderr=sp.PIPE)
        self.addCleanup(self.close)
        self.proc.stdin.write(json.dumps([item(k) for k in ids]).encode())
        self.proc.stdin.close()
        line = self.proc.stderr.readline()
        self.assertIn(b'"settings"', line, line)
        session = json.loads(line)
        self.sid = session["session_id"]
        self.path = Path(session["settings"])
        cfg = json.loads(self.path.read_text())
        self.assertEqual(list(cfg), ["hooks"])
        group, = cfg["hooks"]["PreToolUse"]
        self.assertEqual(group["matcher"], "^Agent$")
        self.cmd = shlex.split(group["hooks"][0]["command"])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)

    def close(self):
        if self.proc.poll() is None:
            import signal
            self.proc.send_signal(signal.SIGINT)
        self.proc.wait(timeout=5)
        for stream in (self.proc.stdout, self.proc.stderr):
            if stream:
                stream.close()

    def call(self, key, call, *, session=None, cwd=None, **changes):
        args = dict(subagent_type="ah-plan-reader", prompt=PROMPT, description=key, model="opus")
        args.update(changes)
        event = dict(tool_name="Agent", hook_event_name="PreToolUse", tool_input=args,
                     cwd=cwd or str(self.cwd), session_id=session or self.sid, tool_use_id=call)
        out = sp.check_output(self.cmd, input=json.dumps(event).encode(), cwd=self.cwd, timeout=6)
        return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "neutral"

    def finish(self, status):
        self.assertEqual(self.proc.wait(timeout=5), status)
        self.assertFalse(self.path.parent.exists())
        check_directory(self.path.parent.parent, os.geteuid())
        self.assertFalse(list(self.cwd.iterdir()))
        return self.proc.stdout.read().decode().splitlines() if self.proc.stdout else []

    def test_same_role_and_prompt_distinct_ids(self):
        self.start("first", "second")
        self.assertEqual(self.call("first", "u1"), "neutral")
        self.assertEqual(self.call("second", "u2"), "neutral")
        lines = self.finish(0)
        self.assertEqual(len(lines), 2)
        for key, line in zip(("first", "second"), lines):
            self.assertIn("id="+key+" |", line)
            self.assertNotIn(PROMPT, line)
            self.assertNotIn(item(key)["prompt_sha256"], line)

    def test_rejected_then_valid_and_racing_duplicates(self):
        self.start("first", "last")
        self.assertEqual(self.call("other", "u", subagent_type="general-purpose"), "neutral")
        for change in (dict(session="different"), dict(cwd="/unrelated"), dict(model="sonnet"),
                       dict(prompt=PROMPT+" "), dict(subagent_type="ah-plan-editor")):
            self.assertEqual(self.call("first", "u", **change), "deny")
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(lambda n: self.call("first", str(n)), (1, 2)), ["neutral", "deny"])
        self.assertEqual(self.call("last", "u"), "neutral")
        self.assertEqual(len(self.finish(1)), 2)

    def test_reused_call_and_expired_listener(self):
        self.start("first", "last")
        self.assertEqual(self.call("first", "u"), "neutral")
        self.assertEqual(self.call("last", "u"), "deny")
        self.assertEqual(self.call("last", "v"), "neutral")
        self.assertEqual(len(self.finish(1)), 2)
        self.assertEqual(self.call("last", "v"), "deny")

    def test_disconnect_after_write_consumes_id(self):
        self.start("first", "last")
        data = dict(id="first", session=self.sid, call="u", cwd=str(self.cwd),
                    expires=str(time.clock_gettime_ns(time.CLOCK_MONOTONIC) + 2_000_000_000),
                    role="ah-plan-reader", model="opus", prompt_sha256=item("first")["prompt_sha256"])
        with socket.socket(socket.AF_UNIX) as sock:
            sock.connect(self.cmd[-1])
            sock.sendall(json.dumps(data).encode()+b"\n")
            sock.shutdown(socket.SHUT_WR)
        self.assertEqual(self.call("first", "x"), "deny")
        self.assertEqual(self.call("last", "y"), "neutral")
        self.assertEqual(len(self.finish(1)), 2)

    def test_blocked_pipe_and_stopped_receiver(self):
        r, w = os.pipe()
        self.addCleanup(os.close, r)
        self.addCleanup(os.close, w)
        os.set_blocking(w, False)
        with self.assertRaises(BlockingIOError):
            while True:
                os.write(w, b"x"*4096)
        os.set_blocking(w, True)
        self.start("first", output=w)
        start = time.monotonic()
        self.assertEqual(self.call("first", "x"), "deny")
        self.assertLess(time.monotonic()-start, 7)
        self.finish(1)
        self.assertIn(b"unknown", self.proc.stderr.read())

    def test_unsafe_base_or_stale_address(self):
        uid = os.geteuid()
        base = self.cwd / "existing"
        base.mkdir(mode=0o700)
        link = self.cwd / "link"
        link.symlink_to(base)
        with self.assertRaises(ValueError):
            check_directory(base, uid + 1)
        with self.assertRaises(ValueError):
            check_directory(link, uid)
        base.chmod(0o755)
        with self.assertRaises(ValueError):
            check_directory(base, uid)
        with self.assertRaises(ValueError):
            check_address(self.cwd / "s-old" / "notify.sock")

    def test_reply_language_fallback(self):
        prefs = self.cwd / "language"
        prefs.write_text("reply=Russian", encoding="utf-8")
        self.start("first", language=None, env=dict(os.environ, AGENT_LANGUAGE_FILE=str(prefs)))
        prefs.unlink()
        self.assertEqual(self.call("first", "u"), "neutral")
        self.assertIn("шаг=2a", self.finish(0)[0])

    def test_full_diagnostic_pipe_does_not_prevent_cleanup(self):
        r, w = os.pipe()
        self.addCleanup(os.close, r)
        self.addCleanup(os.close, w)
        os.set_blocking(w, False)
        with self.assertRaises(BlockingIOError):
            while True:
                os.write(w, b"z"*4096)
        os.set_blocking(w, True)
        p = sp.run(ah_args("notice", "claude", "--timeout", "1"), cwd=self.cwd,
                   input=json.dumps([item("first")]).encode(), stdout=w, stderr=sp.STDOUT, timeout=4)
        self.assertEqual(p.returncode, 2)

    def test_merged_output_stalls_after_start(self):
        r, w = os.pipe()
        self.addCleanup(os.close, w)
        with os.fdopen(r, "rb") as reader, sp.Popen(
            ah_args("notice", "claude", "--timeout", "2"), cwd=self.cwd,
            stdin=sp.PIPE, stdout=w, stderr=sp.STDOUT,
        ) as proc:
            try:
                proc.stdin.write(json.dumps([item("first")]).encode())
                proc.stdin.close()
                info = json.loads(reader.readline())
                self.sid = info["session_id"]
                path = Path(info["settings"])
                cfg = json.loads(path.read_text())
                self.cmd = shlex.split(cfg["hooks"]["PreToolUse"][0]["hooks"][0]["command"])
                os.set_blocking(w, False)
                with self.assertRaises(BlockingIOError):
                    while True:
                        os.write(w, b"z"*4096)
                os.set_blocking(w, True)
                self.assertEqual(self.call("first", "u"), "deny")
                self.assertEqual(proc.wait(timeout=4), 1)
                self.assertFalse(path.exists())
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_timeout_removes_settings(self):
        self.start("first", seconds=1)
        self.assertEqual(self.finish(1), [])
        self.assertEqual(self.call("first", "u"), "deny")

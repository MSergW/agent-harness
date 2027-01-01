"""Offline session panel protocol tests. No window server required."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from core.scripts import notice_panel as panel


class Preparation(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "darwin", "AppKit is macOS-only")
    def test_build_without_opening_a_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            env = {"HOME": str(root), "TMPDIR": str(root), "PATH": "/usr/bin:/bin"}
            if sp.call(["/usr/bin/xcode-select", "-p"], cwd=root, env=env,
                       stdout=sp.DEVNULL, stderr=sp.DEVNULL, timeout=2):
                self.skipTest("Apple developer tools unavailable")
            binary = panel._build(root, env)
            self.assertEqual(binary.parent, root)
            self.assertTrue(os.access(binary, os.X_OK))

    def test_unsupported_skips_tools_and_helper(self):
        with patch.object(sys, "platform", "linux"), patch.object(sp, "Popen") as launch:
            display = panel.Panel(Path.cwd(), "ru")
            self.assertEqual(display.show("notice", time.monotonic() + 1), "unsupported")
            display.close()
            launch.assert_not_called()

    def test_missing_tools_and_compile_timeout(self):
        root = Path.cwd()
        for errors in ([FileNotFoundError()], [None, sp.TimeoutExpired("clang", 10)]):
            with patch.object(sys, "platform", "darwin"), patch.object(sp, "run", side_effect=errors) as run:
                display = panel.Panel(root, "en")
                self.assertEqual(display.show("notice", time.monotonic() + 1), "compiler")
                display.close()
                tools = [call.args[0][0] for call in run.call_args_list]
                self.assertEqual(tools, ["/usr/bin/xcode-select", "/usr/bin/clang"][:len(errors)])
                for call in run.call_args_list:
                    self.assertEqual(call.kwargs["cwd"], root)
                    self.assertEqual(set(call.kwargs["env"]), {"PATH", "HOME", "TMPDIR"})
                    for stream in ("stdin", "stdout", "stderr"):
                        self.assertEqual(call.kwargs[stream], sp.DEVNULL)


@unittest.skipUnless(os.name == "posix", "POSIX pipe transport")
class Transport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def start(self, code, grace=0):
        executable = self.root / "NoticePanel"
        popen = sp.Popen

        def launch(argv, **kwargs):
            self.assertEqual(argv, [str(executable), "ru"])
            self.assertEqual(kwargs["cwd"], self.root)
            self.assertEqual(set(kwargs["env"]), {"PATH", "HOME", "TMPDIR"})
            self.assertEqual(kwargs["stderr"], sp.DEVNULL)
            command = [sys.executable, "-I", "-B", "-u", "-c", "import sys, time\n" + code]
            self.process = popen(command, **kwargs)
            return self.process

        with patch.object(sys, "platform", "darwin"), patch.object(panel, "_build", return_value=executable), \
                patch.object(sp, "Popen", launch):
            display = panel.Panel(self.root, "ru")
        self.addCleanup(display.close)
        linger = patch.object(panel, "GRACE", grace)
        linger.start()
        self.addCleanup(linger.stop)
        return display

    def test_public_lines_and_distinct_visibility_replies(self):
        display = self.start("""
print("ready")
with open("lines", "wb") as target:
    for index, line in enumerate(sys.stdin.buffer):
        target.write(line)
        print("hidden" if index == 0 else "visible")
""", grace=0.1)
        lines = ["id=first | шаг=2б | объём=🌐", "id=second | шаг=2б | объём=文"]
        self.assertEqual(display.show(lines[0], time.monotonic() + 2), "hidden")
        start = time.monotonic()
        self.assertEqual(display.show(lines[1], start + 2), "visible")
        display.close()
        self.assertGreaterEqual(time.monotonic() - start, 0.08)
        self.assertEqual(self.process.poll(), 0)
        self.assertEqual((self.root / "lines").read_text(encoding="utf-8").splitlines(), lines)
        self.assertEqual(display.show("extra", time.monotonic() + 1), "closed")

    def test_incomplete_or_failed_start(self):
        for code in ('print("invalid")', 'sys.exit(1)'):
            display = self.start(code)
            self.assertEqual(display.show("notice", time.monotonic() + 1), "startup")
            display.close()
            self.assertIsNotNone(self.process.poll())

    def test_failed_or_malformed_reply_disables_channel(self):
        for code in ('sys.exit(1)', 'print("visible?")', 'print("visible\\nvisible")'):
            display = self.start('print("ready")\ninput()\n' + code)
            for _ in range(2):
                self.assertEqual(display.show("notice", time.monotonic() + 1), "failed")
            display.close()
            self.assertIsNotNone(self.process.poll())

    def test_partial_reply_and_full_pipe_cannot_stall_next_notice(self):
        for line in ("first", "x" * (2 * 1024 * 1024)):
            display = self.start('print("ready")\nsys.stdin.buffer.read(1)\nprint("vis", end="")\ntime.sleep(10)')
            start = time.monotonic()
            self.assertEqual(display.show(line, start + 0.1), "timeout")
            self.assertEqual(display.show("second", start + 5), "timeout")
            display.close()
            self.assertLess(time.monotonic() - start, 2)
            self.assertIsNotNone(self.process.poll())

    def test_helper_that_ignores_eof_is_reaped(self):
        display = self.start('print("ready")\nsys.stdin.read()\ntime.sleep(10)')
        start = time.monotonic()
        display.close()
        self.assertLess(time.monotonic() - start, 2)
        self.assertIsNotNone(self.process.poll())

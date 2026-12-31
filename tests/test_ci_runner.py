"""Run the CI entry point against isolated suites, never the outer test tree."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

RUNNER = Path(__file__).resolve().parents[1] / "tools/ci_tests.py"


class SerialRunnerTests(unittest.TestCase):
    def run_fixture(self, source, success=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "tools").mkdir()
            (root / "tools/helper.py").write_text("value = 1", encoding="utf-8")
            (root / "tests/test_sample.py").write_text(
                "import unittest\n" + textwrap.dedent(source), encoding="utf-8")
            summary = root / "summary.md"
            summary.write_text("before\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(RUNNER)], cwd=root,
                env=dict(os.environ, GITHUB_STEP_SUMMARY=str(summary)),
                capture_output=True, encoding="utf-8", timeout=15)
            self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
            self.assertEqual(summary.read_text(encoding="utf-8"), "before\n" + result.stdout)
            return result

    def test_timings_cover_setup_cleanup_and_only_ten_slowest(self):
        result = self.run_fixture("""
            import time
            from tools.helper import value
            class Sample(unittest.TestCase):
                def setUp(self):
                    if self._testMethodName == 'test_slow':
                        time.sleep(.025)
                        self.addCleanup(time.sleep, .025)
                def test_slow(self):
                    self.assertEqual(value, 1)
                @unittest.skip("private skip reason")
                def test_skip(self):
                    pass
                @unittest.expectedFailure
                def test_expected(self):
                    self.fail("expected")
            for n in range(10):
                setattr(Sample, 'test_' + str(n), lambda self: None)
        """)
        self.assertIn("private skip reason", result.stderr)
        self.assertIn("s skip test_sample.Sample.test_skip", result.stderr)
        self.assertNotIn("private", result.stdout)
        self.assertIn("Tests 13 | expected_failure 1 | ok 11 | skip 1", result.stdout)
        self.assertIn("s `test_sample`", result.stdout)
        lines = [line for line in result.stdout.splitlines() if "`test_sample." in line]
        self.assertEqual(len(lines), 10)
        self.assertIn("test_slow", lines[0])
        self.assertGreaterEqual(float(lines[0].split()[1][:-1]), .045)

    def test_subtest_and_cleanup_diagnostics_stay_in_log(self):
        result = self.run_fixture("""
            class Sample(unittest.TestCase):
                def test_sub(self):
                    with self.subTest(key='hidden'):
                        self.fail('private assertion')
                def test_cleanup(self):
                    self.addCleanup(lambda: 1 / 0)
                @unittest.expectedFailure
                def test_unexpected(self):
                    pass
        """, False)
        self.assertIn("private assertion", result.stderr)
        self.assertNotIn("Incomplete", result.stderr)
        self.assertIn("ZeroDivisionError", result.stderr)
        self.assertNotIn("private", result.stdout)
        self.assertNotIn("hidden", result.stdout)
        self.assertIn("Tests 3 | error 1 | failure 1 | unexpected_success 1", result.stdout)

    def test_import_fixture_and_discovery_errors(self):
        for source, diagnostic in [
            ("", "empty test results"),
            ("raise ImportError('broken module')", "broken module"),
            ("""
                class Sample(unittest.TestCase):
                    @classmethod
                    def setUpClass(cls):
                        raise RuntimeError('broken fixture')
                    def test_one(self): pass
            """, "broken fixture"),
            ("""
                class Sample(unittest.TestCase):
                    @classmethod
                    def tearDownClass(cls):
                        raise RuntimeError('late fixture error')
                    def test_one(self): pass
            """, "late fixture error"),
            ("""
                class Sample(unittest.TestCase):
                    def run(self, result):
                        result.startTest(self)
                        result.stopTest(self)
                    def test_one(self): pass
            """, "Incomplete"),
        ]:
            with self.subTest(diagnostic=diagnostic):
                result = self.run_fixture(source, False)
                self.assertIn(diagnostic, result.stderr)

    def test_redact_unsafe_id_and_reject_duplicate_ids(self):
        result = self.run_fixture("""
            class Sample(unittest.TestCase):
                def id(self): return 'foo\x60<script>private</script>'
                def test_one(self): pass
                def test_two(self): pass
        """, False)
        self.assertIn("duplicate", result.stderr)
        self.assertIn("redacted", result.stdout)
        self.assertNotIn("private", result.stdout)


class ParallelRunnerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tests").mkdir()

    def module(self, name, source):
        (self.root / "tests" / f"test_{name}.py").write_text(
            "import unittest, os, sys, time\nfrom pathlib import Path\n" + textwrap.dedent(source),
            encoding="utf-8")

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-IB", str(RUNNER), *args], cwd=self.root,
                              env=dict(os.environ, GITHUB_STEP_SUMMARY=str(self.root / "summary")),
                              capture_output=True, encoding="utf-8", timeout=20)

    def test_isolated_whole_modules_overlap_and_keep_output(self):
        for name in ("left", "right"):
            self.module(name, """
                import tempfile
                def setUpModule():
                    print("module", __name__, flush=True)
                    Path(__name__).write_text(tempfile.gettempdir())
                class Sample(unittest.TestCase):
                    def test_one(self):
                        end = time.monotonic() + 8
                        while not (Path("test_left").exists() and Path("test_right").exists()):
                            if time.monotonic() > end:
                                self.fail("no concurrent peer")
                            time.sleep(.025)
                    @unittest.skip("private detail")
                    def test_two(self): pass
            """)
        result = self.invoke("--jobs", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Tests 4 | ok 2 | skip 2", result.stdout)
        self.assertIn("Cumulative process and import overhead", result.stdout)
        self.assertEqual(result.stderr.count("module test_"), 2)
        self.assertEqual(len({(self.root / name).read_text() for name in ("test_left", "test_right")}), 2)
        self.assertEqual((self.root / "summary").read_text(), result.stdout)
        self.assertNotIn("private detail", result.stdout)

    def test_lost_unexpected_duplicate_and_failed_results(self):
        for body in ["return", "self.id = lambda: 'other'\n        super().run(result)",
                     "super().run(result)\n        super().run(result)",
                     "os._exit(0)", "os._exit(23)", "super().run(result)"]:
            with self.subTest(body=body):
                self.module("bad", """class Sample(unittest.TestCase):
    def test_one(self):
        if %r == 'super().run(result)': self.fail("broken")
    def run(self, result):
        %s
""" % (body, body))
                result = self.invoke("--jobs", "4")
                self.assertNotEqual(result.returncode, 0, result.stderr)

    def test_reject_bad_bounds(self):
        for args in [("--jobs", "3"), ("--jobs", "2", "--timeout", "601"), ("--timeout", "3")]:
            with self.subTest(args=args):
                self.assertEqual(self.invoke(*args).returncode, 2)

    def test_crash_and_deadline_kill_waiting_child(self):
        # A waiting bootstrap child can outlive a worker. Probe the OS lock it holds.
        lock = """if os.name == 'nt':
    import msvcrt
    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
else:
    import fcntl
    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
"""
        child = ("import os, time\nfrom pathlib import Path\nstream = open('lock', 'w+b')\n"
                 + lock + "Path('ready').touch()\nwhile Path('ready').exists(): time.sleep(.05)")
        modes = ["crash", "timeout"]
        if os.name == "posix":
            modes.append("nested")
        for mode in modes:
            with self.subTest(mode=mode):
                waiting = child
                if mode == "nested":
                    waiting = "import signal; signal.signal(signal.SIGTERM, signal.SIG_IGN)\n" + child
                self.module("wait", f"""
                    import subprocess
                    class Sample(unittest.TestCase):
                        def test_wait(self):
                            subprocess.Popen([sys.executable, '-IB', '-c', {waiting!r}])
                            while not Path('ready').exists(): time.sleep(.025)
                            if {mode!r} == 'crash': os._exit(17)
                            while Path('ready').exists(): time.sleep(.025)
                """)
                location = self.root
                if mode == "nested":
                    # The controller in the outer group must retire its own worker
                    # group, even after the outer group leader has exited.
                    location = self.root / "nested"
                    (location / "tests").mkdir(parents=True)
                    (self.root / "tests/test_wait.py").rename(location / "tests/test_wait.py")
                    self.module("outer", f"""
                        import subprocess
                        class Outer(unittest.TestCase):
                            def test_wait(self):
                                subprocess.run([sys.executable, "-IB", {str(RUNNER)!r},
                                                "--jobs", "2"], cwd="nested", check=True)
                    """)
                ready = location / "ready"
                try:
                    result = self.invoke("--jobs", "2", "--timeout", "3")
                    self.assertTrue(ready.exists(), result.stderr)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("test_wait", result.stderr)
                    self.assertIn("exited with 17" if mode == "crash" else "deadline exceeded",
                                  result.stderr)
                    with (location / "lock").open("r+b") as stream:
                        exec(lock, {"os": os, "stream": stream})
                finally:
                    ready.unlink(missing_ok=True)

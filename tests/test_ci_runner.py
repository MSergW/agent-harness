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

"""The local run report and the external attempts recorded for it. No network or real clients."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from cli_support import ah_args, fake_provider, test_env

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
import ask


class RunReport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ah report ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home, self.repo = self.root / "home", self.root / "shop"
        self.home.mkdir()
        self.repo.mkdir()
        self.env = test_env(dict(PATH=str(self.root) + os.pathsep + os.environ["PATH"], HOME=str(self.home),
                                 GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
        self.git("init", "-q", "-b", "task/demo")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "plan.md").write_text("# Plan\n", encoding="utf-8")
        self.git("add", "plan.md")
        self.commit("base commit")

    def git(self, *args, cwd=None):
        subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, check=True, capture_output=True)

    def commit(self, subject, cwd=None):
        self.git("commit", "-q", "--allow-empty", "-m", subject, cwd=cwd)

    def ah(self, *args, cwd=None, code=0):
        result = subprocess.run(ah_args(*args), cwd=cwd or self.repo, env=self.env, input="",
                                capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def report(self, *args, cwd=None):
        path = Path(self.ah("report", "plan.md", *args, cwd=cwd).stdout.strip())
        return path, path.read_text(encoding="utf-8")

    def test_refresh_updates_facts_and_keeps_coordinator_text(self):
        path, text = self.report()
        self.assertEqual(path.parent, self.home / ".agent-harness/run-reports")
        self.assertIn("status=draft", text)
        self.assertNotIn("base commit", text)
        path.write_text(text + "Stopped once \\1 for the owner. Ціна\n", encoding="utf-8")
        self.commit("feat: first step")
        again, text = self.report("--final")
        self.assertEqual(again, path)
        self.assertIn("status=final", text)
        self.assertEqual(text.count("feat: first step"), 1)
        self.assertTrue(text.endswith("Stopped once \\1 for the owner. Ціна\n"))
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(status.stdout, b"")

    def test_worktrees_share_a_report_and_a_late_report_accepts_a_base(self):
        path, _ = self.report()
        other = self.root / "shop-2"
        self.git("worktree", "add", "-q", "-b", "task/other", str(other))
        self.assertEqual(self.report(cwd=other)[0], path)
        path.unlink()
        self.commit("feat: before the report")
        self.assertIn("feat: before the report", self.report("--base", "HEAD~1")[1])

    def test_late_report_shows_attempts_since_its_base(self):
        fake_provider(self.root / "claude", '#!/usr/bin/env python3\nprint(\'{"result": "ok"}\')\n')
        self.ah("ask", "claude", "question", "--timeout", "60")
        time.sleep(1.1)  # attempt times have one-second resolution
        self.commit("feat: before the report")
        self.assertRegex(self.report("--base", "HEAD~1")[1], r"claude ask: answered")
        self.assertRegex(self.report()[1], r"claude ask: answered")

    def test_base_corrects_an_existing_report(self):
        self.commit("feat: before the report")
        self.assertNotIn("feat: before the report", self.report()[1])
        self.assertIn("feat: before the report", self.report("--base", "HEAD~1")[1])
        self.assertIn("feat: before the report", self.report()[1])

    def test_external_attempts_include_a_timeout_without_the_question(self):
        self.report()
        fake_provider(self.root / "claude", '''#!/usr/bin/env python3
import json, sys, time
if "slow-marker" in sys.stdin.read():
    time.sleep(30)
print(json.dumps({"result": "answer-marker"}))
''')
        self.ah("ask", "claude", "slow-marker", "--timeout", "2", code=1)
        self.ah("ask", "claude", "quick-marker", "--timeout", "60")
        self.ah("plan-review", "claude", "plan.md", "--timeout", "60")
        _, text = self.report()
        self.assertRegex(text, r"claude ask: timeout, \d+ s of 2 s")
        self.assertRegex(text, r"claude ask: answered, \d+ s of 60 s")
        self.assertRegex(text, r"claude plan-review: answered")
        log = (self.home / ".agent-harness/external-attempts.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("marker", text + log)
        self.git("switch", "-q", "-c", "task/next")
        self.assertIn("none recorded", self.report()[1])

    def test_api_timeout_is_not_recorded_as_a_failure(self):
        # A socket timeout is a plain OSError on Python 3.9.
        with patch.dict(os.environ, dict(self.env, OPENAI_API_KEY="dummy"), clear=True), \
                patch("urllib.request.build_opener") as opener, \
                patch.object(sys, "argv", ["ask", "codex", "question", "--transport", "api"]):
            opener.return_value.open.side_effect = socket.timeout("timed out")
            with self.assertRaises(OSError):
                ask.main()
        log = (self.home / ".agent-harness/external-attempts.jsonl").read_text(encoding="utf-8")
        self.assertEqual(json.loads(log)["outcome"], "timeout")

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_report_is_printed_when_it_cannot_be_saved(self):
        folder = self.home / ".agent-harness"
        folder.mkdir(mode=0o500)
        self.addCleanup(folder.chmod, 0o700)
        result = self.ah("report", "plan.md", code=1)
        self.assertIn("harness-report status=draft", result.stdout)
        self.assertIn("request approval", result.stderr)


if __name__ == "__main__":
    unittest.main()

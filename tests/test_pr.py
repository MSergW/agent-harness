"""Open a PR against a local bare remote with a stand-in for gh. No network."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cli_support import test_env

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
import executables
import pr
import run_report

GH = '''import json, subprocess, sys
from pathlib import Path
log = Path(__file__).with_name("gh.jsonl")
with log.open("a", encoding="utf-8") as out:
    out.write(json.dumps(sys.argv[1:]) + "\\n")
if sys.argv[2] == "create":
    print("https://example.invalid/pull/1")
else:
    remote = str(Path(__file__).with_name("remote.git"))
    head = subprocess.check_output(["git", "-C", remote, "rev-parse", "refs/heads/task/demo"], text=True).strip()
    print(json.dumps({"headRefOid": head, "baseRefName": "main"}))
'''


class OpenPR(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ah pr ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo, self.remote, self.gh = self.root / "shop", self.root / "remote.git", self.root / "gh.py"
        self.repo.mkdir()
        self.gh.write_text(GH, encoding="utf-8")
        env = test_env(dict(PATH=os.environ["PATH"], HOME=str(self.root), GIT_CONFIG_GLOBAL=os.devnull,
                            GIT_CONFIG_NOSYSTEM="1"))
        for active in (patch.dict(os.environ, env, clear=True),
                       patch.object(pr, "gh_command", return_value=[sys.executable, str(self.gh)])):
            active.start()
            self.addCleanup(active.stop)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        self.git("init", "-q", "--bare", "-b", "main", str(self.remote))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("remote", "add", "origin", str(self.remote))
        self.base = self.commit("plan.md")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "-c", "task/demo")
        self.first = self.commit("first.txt")
        self.head = self.commit("ціна $SHA.txt")

    def git(self, *args):
        return subprocess.run(["git", *args], check=True, capture_output=True).stdout.decode().strip()

    def commit(self, name):
        Path(name).write_text("text\n", encoding="utf-8")
        self.git("add", name)
        self.git("commit", "-q", "-m", name)
        return self.git("rev-parse", "HEAD")

    def open(self, head=None, title="feat: $SHA `demo`", plan="plan.md"):
        argv = ["pr", "open", "--plan", plan, "--title", title, "--body-file", "plan.md",
                "--reviewed", self.base, head or self.head, "--check", "PASS_WITH_GAPS", "--gap", "No $LIVE run"]
        with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()) as out:
            pr.main()
        return out.getvalue()

    def calls(self):
        log = self.root / "gh.jsonl"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def remote_head(self):
        return pr.remote_tips("origin", "task/demo")[0]

    def test_opens_one_pr_on_the_reviewed_commit_and_finishes_the_report(self):
        # The branch was already published at an older commit, as in the field case.
        self.git("push", "-q", "origin", f"{self.first}:refs/heads/task/demo")
        out = self.open()
        self.assertEqual(self.remote_head(), self.head)
        self.assertEqual([call[1] for call in self.calls()], ["create", "view"])
        self.assertIn("feat: $SHA `demo`", self.calls()[0])
        self.assertLess(out.index("id=pr-open"), out.index("https://example.invalid/pull/1"))
        self.assertIn("ціна $SHA.txt", out)
        self.assertIn("No $LIVE run", out)
        report = Path(out.splitlines()[-1]).read_text(encoding="utf-8")
        # No report existed, so it starts from the PR base and waits for the coordinator.
        self.assertIn("status=draft", report)
        self.assertIn("first.txt", report)
        self.assertIn("ціна $SHA.txt", report)

    def test_existing_report_is_marked_final(self):
        run_report.save(*run_report.refresh("plan.md"))
        report = Path(self.open().splitlines()[-1]).read_text(encoding="utf-8")
        self.assertIn("status=final", report)
        self.assertNotIn("first.txt", report)

    def test_rejected_push_creates_no_pr(self):
        self.git("push", "-q", "origin", "task/demo")
        other = self.commit("other.txt")
        self.git("push", "-q", "origin", "task/demo")
        self.git("reset", "-q", "--hard", self.head)
        self.head = self.commit("diverged.txt")
        with self.assertRaisesRegex(ValueError, "push failed"):
            self.open()
        self.assertEqual((self.remote_head(), self.calls()), (other, []))

    def test_old_remote_head_creates_no_pr(self):
        # A push that reports success without moving the remote branch.
        self.git("push", "-q", "origin", f"{self.first}:refs/heads/task/demo")
        real = pr.run
        with patch.object(pr, "run", lambda command, action: "" if action == "push" else real(command, action)):
            with self.assertRaisesRegex(ValueError, "no PR created"):
                self.open()
        self.assertEqual(self.calls(), [])

    def test_commit_after_the_review_is_not_published(self):
        with self.assertRaisesRegex(ValueError, "the review covers"):
            self.open(head=self.first)
        self.assertEqual((self.remote_head(), self.calls()), (None, []))

    def test_wrong_plan_path_publishes_nothing(self):
        with self.assertRaisesRegex(ValueError, "plan not found"):
            self.open(plan="plam.md")
        self.assertEqual((self.remote_head(), self.calls()), (None, []))

    def test_remote_base_that_is_not_fetched_gives_the_range_message(self):
        other = self.root / "other"
        self.git("clone", "-q", str(self.remote), str(other))
        for args in (("config", "user.name", "Test"), ("config", "user.email", "test@example.invalid"),
                     ("commit", "-q", "--allow-empty", "-m", "moved"), ("push", "-q", "origin", "main")):
            self.git("-C", str(other), *args)
        with self.assertRaisesRegex(ValueError, "the review covers"):
            self.open()
        self.assertEqual((self.remote_head(), self.calls()), (None, []))


class GhLookup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ah gh ")
        self.addCleanup(tmp.cleanup)
        self.tools, self.project = Path(tmp.name).resolve() / "tools", Path(tmp.name).resolve() / "project"
        self.tools.mkdir()
        self.project.mkdir()
        (self.project / "gh.exe").write_bytes(b"shadow")
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.project)

    def test_tool_in_the_working_directory_is_never_chosen(self):
        with patch.dict(os.environ, {"PATH": os.pathsep.join((".", "", str(self.tools)))}):
            with self.assertRaises(FileNotFoundError):
                executables.windows_tool("gh.exe")
            (self.tools / "gh.exe").touch()
            self.assertEqual(executables.windows_tool("gh.exe"), str(self.tools / "gh.exe"))
            if os.name == "nt":
                self.assertEqual(pr.gh_command(), [str(self.tools / "gh.exe")])


if __name__ == "__main__":
    unittest.main()

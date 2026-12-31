"""Exercise the actual inline workflow logic with no token or network."""
from pathlib import Path
import textwrap
import unittest

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"


class RetryTest(unittest.TestCase):
    def setUp(self):
        workflow = (WORKFLOWS / "retry.yml").read_text(encoding="utf-8")
        source = textwrap.dedent(workflow.split("        run: |\n", 1)[1])
        namespace = {"__name__": "offline"}
        exec(compile(source, "retry.yml", "exec"), namespace)
        namespace["api"] = self.api
        self.retry = namespace["retry"]
        self.run = dict(id=11, run_attempt=1, conclusion="failure", head_branch="feature/ci",
                        head_sha="current", event="push")
        self.job = dict(id=22, runner_id=0, conclusion="cancelled", steps=[],
                        check_run_url="https://api.github.com/repos/example/repo/check-runs/33")
        self.jobs = [dict(conclusion="success"), self.job]
        self.note = "The job was not acquired by Runner of type hosted even after multiple attempts"
        self.posts = []

    def api(self, path, method="GET"):
        if method == "POST":
            self.posts.append(path)
        elif path == "actions/runs/11":
            return self.run
        elif path == "actions/runs/11/attempts/1/jobs?per_page=100":
            return dict(jobs=self.jobs, total_count=len(self.jobs))
        elif path == "check-runs/33/annotations":
            return [dict(message=self.note)]
        elif path in ("git/ref/heads/feature/ci", "git/ref/pull/42/head"):
            return {"object": {"sha": "current"}}
        else:
            self.fail(path)

    def test_capacity(self):
        self.retry(self.run)
        self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_multiple_unassigned(self):
        self.jobs.append(dict(self.job, id=44, conclusion="failure"))
        self.retry(self.run)
        self.assertEqual(self.posts, ["actions/runs/11/rerun-failed-jobs"])

    def test_pr(self):
        self.retry(dict(self.run, event="pull_request", pull_requests=[dict(number=42)]))
        self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_preserve_failures_and_cancellations(self):
        self.retry(dict(self.run, head_sha="old"))
        self.run["run_attempt"] = 2
        self.retry(self.run)
        self.run["run_attempt"] = 1
        self.jobs.append(dict(self.job, conclusion="failure", steps=[{"name": "Offline suite"}]))
        self.retry(self.run)
        self.jobs.pop()
        self.note = "Cancelled by user"
        self.retry(self.run)
        self.assertEqual(self.posts, [])

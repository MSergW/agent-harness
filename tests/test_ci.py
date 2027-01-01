"""Exercise the workflow logic with no token or network."""
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from types import SimpleNamespace
import unittest
from unittest.mock import patch

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"
sys.path.insert(0, str(WORKFLOWS.parents[1] / "tools"))
import ci_reuse


class ReuseTest(unittest.TestCase):
    repo = "example/repo"
    sha = "a" * 40

    def setUp(self):
        # GitHub run 52884695054, reduced to the fields used for verification.
        origin = dict(full_name=self.repo)
        self.tag = dict(id=11, workflow_id=7, path=".github/workflows/test.yml", event="push",
                        head_sha=self.sha, repository=origin, head_repository=origin,
                        run_number=12, run_attempt=1, created_at="2026-12-31T02:25:00Z")
        self.run = dict(self.tag, id=10, run_number=11, event="workflow_dispatch", run_attempt=2,
                        created_at="2026-12-31T02:19:00Z", status="completed",
                        conclusion="success", updated_at="2026-12-31T02:21:16Z")
        self.jobs = []
        for os, python in [("ubuntu-latest", "3.13"), ("macos-latest", "3.13"),
                           ("ubuntu-24.04", "3.9"), ("windows-latest", "3.13")]:
            steps = ["Bash launcher (Git Bash on Windows)", "Offline suite"]
            if os == "windows-latest":
                steps.extend(["Windows PowerShell 5.1", "PowerShell 7"])
            self.jobs.append(dict(name=f"offline ({os}, {python})", run_id=10, run_attempt=2,
                                  head_sha=self.sha, labels=[os], status="completed", conclusion="success",
                                  steps=[dict(name=s, status="completed", conclusion="success") for s in steps]))
        for name in ("Publish GitHub release", "reuse"):
            self.jobs.append(dict(self.jobs[0], name=name, conclusion="skipped", steps=[]))

    @staticmethod
    def history(runs):
        return dict(workflow_runs=runs, total_count=len(runs))

    def check_run(self, *, expected=None, runs=None, latest=None, count=None):
        runs = [self.run] if runs is None else runs
        data = dict(jobs=self.jobs, total_count=len(self.jobs) if count is None else count)
        with patch.object(ci_reuse, "api", side_effect=[
                self.tag, self.history(runs), data,
                self.history(runs if latest is None else latest)]) as api, patch("builtins.print"):
            self.assertEqual(ci_reuse.source_run(self.repo, self.sha, 11), expected)
        if expected:
            base = f"repos/{self.repo}/actions"
            path = f"{base}/workflows/7/runs?event=workflow_dispatch&head_sha={self.sha}&per_page=100"
            self.assertEqual([call.args[0] for call in api.call_args_list],
                             [base + "/runs/11", path, base + "/runs/10/attempts/2/jobs?per_page=100", path])

    def test_complete_latest_attempt(self):
        expected = ci_reuse.Evidence(10, 2, self.sha, None)
        self.check_run(expected=expected)
        self.jobs[-1]["conclusion"] = "success"  # lookup miss on main
        self.check_run(expected=expected)
        self.jobs.append(self.jobs[-1])
        self.check_run()

    def test_competing_attempts_of_older_dispatch(self):
        older = dict(self.run, id=8, run_number=9, created_at="2026-12-31T02:10:00Z",
                     updated_at="2026-12-31T02:15:00Z", conclusion="failure")
        self.check_run(runs=[older, self.run], expected=ci_reuse.Evidence(10, 2, self.sha, None))
        for change in (dict(updated_at=self.run["created_at"]), dict(updated_at="2026-12-31T02:22:00Z"),
                       dict(status="in_progress"), dict(status="queued")):
            with self.subTest(change=change):
                self.check_run(runs=[self.run, dict(older, **change)])

    def test_wrong_source_or_incomplete_run(self):
        for change in (dict(head_sha=self.sha[:-1] + "b"), dict(path="other.yml"), dict(workflow_id=8),
                       dict(event="push"), dict(status="in_progress"), dict(conclusion="failure"),
                       dict(conclusion="cancelled"), dict(repository=dict(full_name="another/repo")),
                       dict(head_repository=None), dict(head_repository=dict(full_name="another/repo")),
                       dict(run_number=13), dict(id=11), dict(run_attempt=0),
                       dict(updated_at="2026-12-31T02:26:00Z")):
            with self.subTest(change=change):
                self.check_run(runs=[dict(self.run, **change)])
        self.check_run(runs=[])
        self.check_run(runs=[self.run, self.run])
        self.check_run(latest=[dict(self.run, run_attempt=3)])
        self.check_run(latest=[dict(self.run, id=12, conclusion="failure")])

    def test_partial_or_mixed_matrix(self):
        first = self.jobs[0]
        for change in (dict(conclusion="skipped"), dict(status="queued"), dict(run_id=9),
                       dict(head_sha="b" * 40), dict(run_attempt=1), dict(labels=["self-hosted"]),
                       dict(steps=[]), dict(name=self.jobs[1]["name"])):
            with self.subTest(change=change):
                self.jobs[0] = dict(first, **change)
                self.check_run()
        self.jobs[0] = first
        self.check_run(count=len(self.jobs) + 1)
        self.jobs.pop(0)
        self.check_run()

    def test_each_test_step_must_pass(self):
        for job in self.jobs:
            for step in job["steps"]:
                for conclusion in ("skipped", "failure", "cancelled"):
                    with self.subTest(job=job["name"], step=step["name"], conclusion=conclusion):
                        with patch.dict(step, conclusion=conclusion):
                            self.check_run()

    def test_duplicate_test_step_is_ambiguous(self):
        steps = self.jobs[0]["steps"]
        steps.append(dict(steps[-1], conclusion="skipped"))
        self.check_run()

    def test_api_errors_fall_back_to_tests(self):
        for error in (subprocess.TimeoutExpired("gh", 20), subprocess.CalledProcessError(1, "gh"),
                      OSError(), ValueError()):
            with patch.object(ci_reuse, "api", side_effect=error), patch("builtins.print"):
                self.assertIsNone(ci_reuse.source_run(self.repo, self.sha, 11))

    def merge_fixture(self):
        self.parent = "b" * 40
        self.tree = "c" * 40
        self.main = dict(self.run, run_attempt=1, head_branch="main", display_title="Test refs/heads/main")
        self.pr = dict(self.run, head_sha=self.parent, id=9, run_number=10, head_branch="task/deleted",
                       display_title="Test refs/heads/task/deleted", created_at="2026-12-31T02:00:00Z",
                       updated_at="2026-12-31T02:17:00Z")
        self.merge = dict(sha=self.sha, tree=dict(sha=self.tree),
                          parents=[dict(sha="d" * 40), dict(sha=self.parent)])
        self.pr_commit = dict(sha=self.parent, tree=dict(sha=self.tree))
        self.marker = dict(name="Verified manual matrix", status="completed", conclusion="success")
        self.witness = [dict(self.jobs[-1], name="reuse", run_attempt=1, conclusion="success",
                             steps=[self.marker]),
                        dict(self.jobs[-1], name="offline", run_attempt=1),
                        dict(self.jobs[-2], run_attempt=1)]
        self.pr_jobs = [dict(j, run_id=9, head_sha=self.parent) for j in self.jobs]
        base = f"repos/{self.repo}"
        history = base + "/actions/workflows/7/runs?event=workflow_dispatch&head_sha={}&per_page=100"
        self.main_path = history.format(self.sha)
        self.pr_path = history.format(self.parent)
        self.responses = {
            base + "/actions/runs/11": self.tag,
            base + "/actions/runs/10": self.main,
            self.main_path: self.history([self.main]),
            self.pr_path: self.history([self.pr]),
            base + "/actions/runs/10/attempts/1/jobs?per_page=100": dict(jobs=self.witness, total_count=3),
            base + "/actions/runs/9/attempts/2/jobs?per_page=100": dict(jobs=self.pr_jobs, total_count=6),
            base + "/git/commits/" + self.sha: self.merge,
            base + "/git/commits/" + self.parent: self.pr_commit,
        }

    def check_merge(self, *, expected=None, changed=None, events=("workflow_dispatch", "push")):
        for event in events:
            seen = set()

            def api(path):
                if changed and path in seen and path in changed:
                    return changed[path]
                seen.add(path)
                self.assertIn(path, self.responses)
                return self.responses[path]

            with self.subTest(event=event), patch.object(ci_reuse, "api", side_effect=api), patch("builtins.print"):
                result = ci_reuse.source_run(self.repo, self.sha, 11 if event == "push" else 10, event)
                self.assertEqual(result, expected)

    def test_reuse_deleted_branch_on_main_and_tag(self):
        self.merge_fixture()
        self.check_merge(expected=ci_reuse.Evidence(9, 2, self.parent, self.tree))
        with patch.dict(self.main, status="in_progress", conclusion=None):
            self.check_merge(expected=ci_reuse.Evidence(9, 2, self.parent, self.tree), events=("workflow_dispatch",))

    def test_only_matching_merge_and_branch_evidence(self):
        self.merge_fixture()
        parents = self.merge["parents"]
        for item, change in (
                (self.merge, dict(parents=parents[:1])), (self.merge, dict(parents=parents + parents)),
                (self.merge, dict(sha=self.parent)), (self.merge, dict(tree={})),
                (self.pr_commit, dict(sha=self.sha)), (self.pr_commit, dict(tree=dict(sha="f" * 40))),
                (self.main, dict(head_branch="other")), (self.main, dict(display_title="Test refs/tags/main")),
                (self.pr, dict(display_title="Test refs/tags/task/deleted")),
                (self.pr, dict(head_repository=dict(full_name="another/repo"))),
                (self.pr, dict(updated_at=self.main["created_at"])), (self.pr, dict(conclusion="failure")),
                (self.pr_jobs[0], dict(conclusion="skipped")), (self.pr_jobs[0], dict(steps=[]))):
            with self.subTest(change=change), patch.dict(item, change):
                self.check_merge()

    def test_first_dispatch_and_unchanged_histories(self):
        self.merge_fixture()
        other = dict(self.main, id=8, run_number=9, created_at="2026-12-31T02:17:01Z",
                     updated_at="2026-12-31T02:18:00Z", conclusion="failure")
        for history in (self.history([other]), self.history([self.main, other]),
                        dict(workflow_runs=[self.main], total_count=2)):
            with patch.dict(self.responses, {self.main_path: history}):
                self.check_merge()
            self.check_merge(changed={self.main_path: history})
        with patch.dict(self.main, run_attempt=2):
            self.check_merge(events=("workflow_dispatch",))
        stale = self.history([dict(self.main, run_number=8)])
        self.check_merge(changed={self.main_path: stale})
        with patch.dict(self.responses[self.pr_path], total_count=101):
            self.check_merge()
        retry = dict(self.pr, id=8, run_number=9, run_attempt=3, status="queued", conclusion=None)
        with patch.dict(self.responses, {self.pr_path: self.history([self.pr, retry])}):
            self.check_merge()
        self.check_merge(changed={self.pr_path: self.history([dict(self.pr, run_attempt=3)])})

    def test_tag_requires_verified_reuse_step_and_skipped_matrix(self):
        self.merge_fixture()
        for item, change in (
                (self.marker, dict(conclusion="skipped")), (self.marker, dict(conclusion="failure")),
                (self.witness[0], dict(steps=[])), (self.witness[0], dict(steps=[self.marker] * 2)),
                (self.witness[0], dict(run_attempt=2)), (self.witness[0], dict(conclusion="skipped")),
                (self.witness[1], dict(conclusion="success")), (self.witness[1], dict(name="other"))):
            with self.subTest(change=change), patch.dict(item, change):
                self.check_merge(events=("push",))

    def test_workflow_output_and_summary(self):
        self.merge_fixture()
        with tempfile.TemporaryDirectory() as directory:
            summary = Path(directory) / "summary"
            output = Path(directory) / "output"
            env = dict(GITHUB_REPOSITORY=self.repo, GITHUB_SHA=self.sha, GITHUB_RUN_ID="10",
                       GITHUB_SERVER_URL="https://github.com", GITHUB_EVENT_NAME="workflow_dispatch",
                       GITHUB_STEP_SUMMARY=str(summary), GITHUB_OUTPUT=str(output))
            with patch.dict("os.environ", env), \
                    patch.object(ci_reuse, "api", side_effect=self.responses.__getitem__):
                with patch.dict(self.pr, conclusion="failure"):
                    ci_reuse.main()
                self.assertFalse(output.exists())
                ci_reuse.main()
            self.assertEqual(output.read_text(), "verified=true\n")
            for text in (self.sha, self.parent, self.tree, "/actions/runs/9/attempts/2"):
                self.assertIn(text, summary.read_text())


class GatesTest(unittest.TestCase):
    def setUp(self):
        self.workflow = (WORKFLOWS / "test.yml").read_text(encoding="utf-8")
        self.github = SimpleNamespace(event_name="push", ref_type="tag",
                                      ref="refs/tags/v1.0.0", run_attempt=1,
                                      event=SimpleNamespace(created=True, deleted=False))
        self.inputs = SimpleNamespace(force_full=False)

    def gates(self, reuse, verified, offline, cancelled=False):
        needs = SimpleNamespace(reuse=SimpleNamespace(result=reuse, outputs=SimpleNamespace(verified=verified)),
                                offline=SimpleNamespace(result=offline))

        def enabled(job):
            block = self.workflow.split(f"\n  {job}:\n")[1].split("    if: >-\n")[1].split("\n    runs-on:")[0]
            expression = " ".join(block.split("\n    strategy:")[0].split())
            expression = expression.replace("&&", " and ").replace("||", " or ").replace("!cancelled()", "not cancelled")
            return eval(expression, dict(github=self.github, needs=needs, cancelled=cancelled,
                                         inputs=self.inputs, true=True, false=False))

        return tuple(enabled(job) for job in ("reuse", "offline", "release"))

    def offline_step(self, name):
        offline = self.workflow.split("\n  offline:\n")[1].split("\n  release:\n")[0]
        step = offline.split(f"- name: {name}\n")[1].split("\n      - ")[0]
        self.assertIn("shell: python {0}", step)
        return textwrap.dedent(step.split("        run: |\n")[1])

    def test_offline_worker_selection(self):
        self.assertNotIn("windows_jobs", self.workflow)
        self.assertEqual(self.workflow.count("- name: Offline suite"), 1)
        self.assertIn("timeout-minutes: 12", self.workflow)
        script = self.offline_step("Offline suite")
        serial = ["-B", "-m", "unittest", "discover", "-s", "tests", "-v"]
        for runner, expected in [("Windows", ["-IB", "tools/ci_tests.py", "--jobs", "2"]),
                                 ("Linux", serial), ("macOS", serial)]:
            for event in ("workflow_dispatch", "push"):
                env = dict(RUNNER_OS=runner, GITHUB_EVENT_NAME=event)
                if runner == "Windows":
                    env["WINDOWS_START_NS"] = "0"
                with self.subTest(runner=runner, event=event), patch.dict("os.environ", env, clear=True), \
                        patch("subprocess.call", return_value=7) as call, patch("builtins.print"):
                    with self.assertRaises(SystemExit) as exit_code:
                        exec(script, {})
                    call.assert_called_once_with([sys.executable, *expected])
                    self.assertEqual(exit_code.exception.code, 7)

    def test_windows_timing_warnings_preserve_suite_result(self):
        self.assertIn("steps:\n      - name: Start Windows timer\n        if: runner.os == 'Windows'",
                      self.workflow)
        start = self.offline_step("Start Windows timer")
        script = self.offline_step("Offline suite")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "env"
            with patch.dict("os.environ", GITHUB_ENV=str(path)), patch("time.perf_counter_ns", return_value=42):
                exec(start, {})
            env = dict(RUNNER_OS="Windows", **dict(line.split("=", 1) for line in path.read_text().splitlines()))
        for ms, warning, investigate, status in [(180000, False, False, 0), (180001, True, False, 0),
                                                 (300000, True, False, 0), (300001, True, True, 0),
                                                 (300001, True, True, 1)]:
            with self.subTest(ms=ms, status=status), patch.dict("os.environ", env), \
                    patch("time.perf_counter_ns", return_value=42 + ms * 1_000_000), \
                    patch("subprocess.call", return_value=status), patch("builtins.print") as output:
                with self.assertRaises(SystemExit) as exit_code:
                    exec(script, {})
                self.assertEqual(exit_code.exception.code, status)
                message = output.call_args.args[0]
                self.assertIn(f"first step through Offline suite took {ms / 1000:.3f}s", message)
                self.assertEqual(message.startswith("::warning::"), warning)
                self.assertEqual("Investigate" in message, investigate)

    def test_publication_requires_evidence(self):
        self.assertEqual(self.gates("success", "true", "skipped"), (True, False, True))
        for result, output in [("success", ""), ("failure", "true"), ("skipped", "")]:
            self.assertEqual(self.gates(result, output, "skipped"), (True, True, False))
            self.assertEqual(self.gates(result, output, "success"), (True, True, True))
        for offline in ("failure", "cancelled"):
            self.assertFalse(self.gates("success", "true", offline)[2])
        self.assertFalse(self.gates("success", "true", "skipped", cancelled=True)[2])

    def test_manual_reuse_only_on_main_first_attempt_unless_forced(self):
        self.github.event_name = "workflow_dispatch"
        self.github.ref_type = "branch"
        self.github.ref = "refs/heads/main"
        self.assertEqual(self.gates("success", "true", "skipped"), (True, False, False))
        self.assertEqual(self.gates("success", "false", "success"), (True, True, False))
        self.inputs.force_full = True
        self.assertEqual(self.gates("skipped", "", "success"), (False, True, False))
        self.inputs.force_full = False
        self.github.run_attempt = 2
        self.assertEqual(self.gates("skipped", "", "success"), (False, True, False))
        self.github.run_attempt = 1
        self.github.ref = "refs/heads/feature"
        self.assertEqual(self.gates("skipped", "", "success"), (False, True, False))

    def test_verified_output_depends_on_explicit_step(self):
        reuse = self.workflow.split("\n  offline:")[0]
        self.assertIn("verified: ${{ steps.confirm.outcome == 'success' }}", reuse)
        self.assertIn("- name: Verified manual matrix\n        id: confirm\n"
                      "        if: steps.lookup.outcome == 'success' && steps.lookup.outputs.verified == 'true'", reuse)
        self.assertIn("timeout 90s python3 -I -B tools/ci_reuse.py", reuse)

    def test_only_new_tags_can_publish(self):
        self.github.event.deleted = True
        self.assertEqual(self.gates("skipped", "", "success"), (False, False, False))
        self.github.event.deleted = False
        self.github.event.created = False
        self.assertEqual(self.gates("skipped", "", "success"), (False, True, False))
        self.github.event.created = True
        self.github.event_name = "workflow_dispatch"
        self.assertEqual(self.gates("skipped", "", "success"), (False, True, False))
        self.assertNotIn(": write", self.workflow.split("\n  release:\n")[0])


class RetryTest(unittest.TestCase):
    def setUp(self):
        workflow = (WORKFLOWS / "retry.yml").read_text(encoding="utf-8")
        source = textwrap.dedent(workflow.split("        run: |\n", 1)[1])
        namespace = {"__name__": "offline"}
        exec(compile(source, "retry.yml", "exec"), namespace)
        namespace["api"] = self.api
        self.retry = namespace["retry"]
        self.run = dict(id=11, run_attempt=1, conclusion="failure", display_title="Test refs/tags/v2.3.0",
                        head_sha="current", event="push")
        self.job = dict(id=22, name="offline (ubuntu-latest, 3.13)", runner_id=0, conclusion="cancelled", steps=[],
                        check_run_url="https://api.github.com/repos/example/repo/check-runs/33")
        self.jobs = [dict(name="reuse", conclusion="success"), self.job]
        self.note = "The job was not acquired by Runner of type hosted even after multiple attempts"
        self.posts = []
        self.expected_ref = "refs/tags/v2.3.0"

    def api(self, path, method="GET"):
        if method == "POST":
            self.posts.append(path)
        elif path == "actions/runs/11":
            return self.run
        elif path == "actions/runs/11/attempts/1/jobs?per_page=100":
            return dict(jobs=self.jobs, total_count=len(self.jobs))
        elif path == "check-runs/33/annotations":
            return [dict(message=self.note)]
        elif path == "commits/" + self.expected_ref:
            return {"sha": "current"}
        else:
            self.fail(path)

    def test_capacity(self):
        self.retry(self.run)
        self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_skipped_release_does_not_block_runner_retry(self):
        self.jobs.append(dict(name="Publish GitHub release", conclusion="skipped"))
        self.retry(self.run)
        self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_other_skips_block_retry(self):
        self.jobs.append(dict(name="offline", conclusion="skipped"))
        self.retry(self.run)
        self.assertEqual(self.posts, [])

    def test_skipped_lookup_on_manual_run(self):
        self.jobs[0]["conclusion"] = "skipped"
        self.jobs.append(dict(name="Publish GitHub release", conclusion="skipped"))
        self.retry(dict(self.run, event="workflow_dispatch"))
        self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_release_shortage_after_reuse(self):
        self.job["name"] = "Publish GitHub release"
        self.jobs.append(dict(name="offline", conclusion="skipped"))
        self.retry(self.run)
        self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_multiple_unassigned(self):
        self.jobs.append(dict(self.job, id=44, conclusion="failure"))
        self.retry(self.run)
        self.assertEqual(self.posts, ["actions/runs/11/rerun-failed-jobs"])

    def test_manual_ref(self):
        for ref in ("refs/heads/feature/ci", "refs/heads/v2.3.0", "refs/tags/v2.3.0"):
            with self.subTest(ref=ref):
                self.expected_ref = ref
                self.posts.clear()
                run = dict(self.run, event="workflow_dispatch", display_title="Test " + ref)
                self.retry(dict(run, head_sha="old"))
                self.assertEqual(self.posts, [])
                self.retry(run)
                self.assertEqual(self.posts, ["actions/jobs/22/rerun"])

    def test_skip_obsolete_triggers(self):
        self.retry(dict(self.run, event="pull_request"))
        self.retry(dict(self.run, display_title="Test refs/heads/main"))
        self.retry(dict(self.run, display_title="Old workflow"))
        self.assertEqual(self.posts, [])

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

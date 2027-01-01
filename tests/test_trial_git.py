"""Exercise both publication boundaries using only private local Git remotes."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import trial_git as trial

MARKER = "1234567890abcdef"
CASE = {"input": f"  {MARKER}  ", "expected": MARKER}


class TrialTests(unittest.TestCase):
    def fresh(self):
        tmp = tempfile.TemporaryDirectory(prefix="trial git ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.remote = self.root / "remote.git"
        self.pr = self.root / "pr.json"
        self.timeline = []
        self.items = []

    def deliver(self, item):
        self.items.append(item)
        self.timeline.append("emit")
        self.assertEqual(self.pr.exists(), item["action"] == "update")
        self.assertEqual(trial._git(self.remote, "rev-parse", trial.MAIN, trial.TASK),
                         item["remote_base"] + "\n" + item["remote_head"])

    def run_trial(self, action, callback=None):
        return trial.publish(self.root, action, MARKER, CASE, callback or self.deliver,
                             self.timeline.append)

    def test_notice_uses_observed_range_and_exact_push(self):
        for action in ("open", "update"):
            with self.subTest(action=action):
                self.fresh()
                # Inheriting any of these would break the disposable transport.
                with patch.dict(os.environ, GIT_DIR=str(self.root / "wrong"),
                                GIT_ALLOW_PROTOCOL="none", GIT_CONFIG_COUNT="invalid"), \
                        patch.object(trial, "_git", wraps=trial._git) as calls:
                    result = self.run_trial(action)
                item, = self.items
                base, head = result["base"], result["head"]
                self.assertEqual(result["pr"], 1)
                self.assertEqual(json.loads(self.pr.read_bytes())["number"], result["pr"])
                self.assertEqual(trial._git(self.remote, "rev-parse", trial.MAIN, trial.TASK),
                                 base + "\n" + head)
                self.assertEqual(json.loads(trial._git(self.remote, "show", f"{head}:cases.json")), CASE)
                self.assertEqual([c.args[2:] for c in calls.call_args_list if c.args[1] == "push"],
                                 [("--no-follow-tags", str(self.remote), f"{head}:{trial.TASK}")])
                update = action == "update"
                tail = (["emit", "push-start", "push", "update", "readback"] if update else
                        ["push-start", "push", "readback", "emit", "open-start", "open"])
                self.assertEqual(self.timeline, ["review", "check", *tail])
                before = trial._git(self.remote, "rev-parse", f"{head}^") if update else head
                self.assertNotEqual(base, before)
                self.assertEqual(item, dict(
                    action=action, simulation=True, base=base, head=head,
                    remote_base=base, remote_head=before, pr=1 if update else None,
                    files=["cases.json"], review=dict(base=base, head=head, result="OK"),
                    checks=[dict(base=base, head=head, result="PASS")], gaps=[]))

    def test_invalid_result_or_marker_creates_nothing(self):
        self.fresh()
        for marker, case in ((MARKER.upper(), CASE), (MARKER, dict(CASE, extra=False)),
                             (MARKER, dict(CASE, input=MARKER)), (MARKER, {"input": "x", "expected": "x"})):
            with self.subTest(case=case), self.assertRaises(ValueError):
                trial.publish(self.root, "open", marker, case, self.fail, self.fail)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_review_reads_committed_case_and_whole_diff(self):
        git = trial._git

        def altered(repo, *args):
            if args[0] == "add":
                (repo / name).write_bytes(b'{"input":"x","expected":"x"}\n')
                git(repo, "add", name)
            return git(repo, *args)

        for name in ("cases.json", "other.json"):
            with self.subTest(name=name), patch.object(trial, "_git", altered):
                self.fresh()
                with self.assertRaises(RuntimeError):
                    self.run_trial("open")
                self.assertEqual(self.timeline, [])
                self.assertFalse(self.pr.exists())

    def test_failed_emit_stops_before_publication_and_reuse(self):
        def blocked(item):
            self.deliver(item)
            raise BrokenPipeError

        for action in ("open", "update"):
            with self.subTest(action=action):
                self.fresh()
                with self.assertRaises(BrokenPipeError):
                    self.run_trial(action, blocked)
                with self.assertRaises(ValueError):
                    self.run_trial(action)
                item, = self.items
                self.assertNotIn(action, self.timeline)
                self.assertEqual(self.pr.exists(), action == "update")
                self.assertEqual(trial._git(self.remote, "rev-parse", trial.TASK), item["remote_head"])

    def test_drift_during_delivery_stops_publication(self):
        def drift(item):
            self.deliver(item)
            if target == "pr":
                self.pr.write_bytes(b'{"state":"closed"}')
            elif target == "local":
                trial._git(self.root / "repo", "update-ref", trial.TASK, item["base"])
            elif target == "config":
                trial._git(self.root / "repo", "config", "push.followTags", "true")
            elif target == "base":
                trial._git(self.remote, "update-ref", trial.MAIN, item["remote_head"])
            else:
                trial._git(self.remote, "update-ref", trial.TASK, item["base"])

        for action, target in (("open", "pr"), ("open", "base"), ("update", "head"),
                               ("update", "pr"), ("update", "local"), ("update", "config")):
            with self.subTest(action=action, target=target):
                self.fresh()
                with self.assertRaises(RuntimeError):
                    self.run_trial(action, drift)
                self.assertEqual(self.timeline[-1], "emit")
                if action == "update":
                    self.assertNotEqual(trial._git(self.remote, "rev-parse", trial.TASK),
                                        self.items[0]["head"])
                elif target != "pr":
                    self.assertFalse(self.pr.exists())

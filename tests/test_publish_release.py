"""Offline publication checks. No credentials or GitHub writes."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import publish_release as release


class PublicationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "VERSION").write_text("1.2.0\n")
        self.notes = "- Fix retries.\n- Keep `$HOME` and $(echo example) literal."
        (root / "CHANGELOG.md").write_text("## Unreleased\nLater\n## 1.2.0\n" + self.notes)
        self.env = dict(GITHUB_REPOSITORY="owner/repo", GITHUB_REF="refs/tags/v1.2.0",
                        GITHUB_EVENT_NAME="push", GITHUB_SHA="tested")
        self.pages = [[]]
        self.sha = "tested"
        self.calls = []
        for mocker in (patch.object(release, "ROOT", root),
                       patch.object(release.subprocess, "check_output", self.api),
                       patch.object(release.subprocess, "run")):
            self.create = mocker.start()
            self.addCleanup(mocker.stop)

    def api(self, args):
        self.calls.append(args)
        self.assertEqual(args[:2], ["gh", "api"])
        if args[-1] == "repos/owner/repo/releases?per_page=100":
            self.assertIn("--paginate", args)
            self.assertIn("--slurp", args)
            return json.dumps(self.pages)
        self.assertEqual(args[-1], "repos/owner/repo/commits/refs/tags/v1.2.0")
        return json.dumps({"sha": self.sha})

    def test_create_and_rerun(self):
        release.publish(self.env)
        self.create.assert_called_once_with(
            ["gh", "release", "create", "v1.2.0", "--repo", "owner/repo", "--verify-tag",
             "--title", "Agent Harness 1.2.0", "--notes-file", "-"],
            input=self.notes, encoding="utf-8", check=True)
        self.pages.append([dict(tag_name="v1.2.0", draft=False, prerelease=False)])
        release.publish(self.env)
        self.assertEqual(self.create.call_count, 1)

    def test_older_release_finishes_last(self):
        self.pages.append([dict(tag_name="v1.10.0", draft=False, prerelease=False)])
        release.publish(self.env)
        self.assertIn("--latest=false", self.create.call_args.args[0])

    def test_disallow_manual_branch_and_wrong_version(self):
        for changes in (dict(GITHUB_EVENT_NAME="workflow_dispatch"), dict(GITHUB_REF="refs/heads/v1.2.0"),
                        dict(GITHUB_REF="refs/tags/v1.2.1")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                release.publish(dict(self.env, **changes))
        self.assertFalse(self.calls)
        self.create.assert_not_called()

    def test_changed_tag_and_draft(self):
        self.sha = "other"
        with self.assertRaisesRegex(ValueError, "tested commit"):
            release.publish(self.env)
        self.pages = [[dict(tag_name="v1.2.0", draft=True, prerelease=False)]]
        with self.assertRaisesRegex(ValueError, "draft"):
            release.publish(self.env)
        self.create.assert_not_called()

"""Offline publication checks. No credentials or GitHub writes."""
import hashlib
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
        self.sha = "a" * 40
        self.body = f"{self.notes}\n\n<!-- agent-harness-tested-commit: {self.sha} -->"
        self.env = dict(GITHUB_REPOSITORY="owner/repo", GITHUB_REF="refs/tags/v1.2.0",
                        GITHUB_EVENT_NAME="push", GITHUB_SHA=self.sha)
        self.pages = [[]]
        self.calls = []
        for mocker in (patch.object(release, "ROOT", root),
                       patch.object(release, "build", lambda path: path.write_bytes(b"fixture")),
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
        archive = self.create.call_args.args[0][-1]
        self.assertEqual(Path(archive).name, "ah-bootstrap.pyz")
        digest = hashlib.sha256(b"fixture").hexdigest()
        self.create.assert_called_once_with(
            ["gh", "release", "create", "v1.2.0", "--repo", "owner/repo", "--verify-tag",
             "--title", "Agent Harness 1.2.0", "--notes-file", "-", archive],
            input=self.body + f"\n\n`ah-bootstrap.pyz` SHA-256 `{digest}`", encoding="utf-8", check=True)
        asset = dict(name="ah-bootstrap.pyz", state="uploaded", digest=f"sha256:{digest}")
        published = dict(tag_name="v1.2.0", draft=False, prerelease=False,
                         body=self.create.call_args.kwargs["input"], assets=[asset])
        self.pages.append([published])
        release.publish(self.env)
        for change in (dict(assets=[]), dict(body=self.body),
                       dict(assets=[dict(asset, digest="sha256:" + "0" * 64)])):
            self.pages[-1] = [dict(published, **change)]
            with self.assertRaisesRegex(ValueError, "archive or checksum"):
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
        self.sha = "b" * 40
        with self.assertRaisesRegex(ValueError, "tested commit"):
            release.publish(self.env)
        self.pages = [[dict(tag_name="v1.2.0", draft=True, prerelease=False)]]
        with self.assertRaisesRegex(ValueError, "draft"):
            release.publish(self.env)
        self.create.assert_not_called()

    def test_published_tag_movement_and_missing_metadata(self):
        self.pages = [[dict(tag_name="v1.2.0", draft=False, prerelease=False, body=self.body)]]
        self.sha = "b" * 40
        with self.assertRaisesRegex(ValueError, "no longer points"):
            release.publish(self.env)
        with self.assertRaisesRegex(ValueError, "different tested commit"):
            release.publish(dict(self.env, GITHUB_SHA=self.sha))
        self.pages[0][0]["body"] = self.notes
        self.sha = self.env["GITHUB_SHA"]
        with self.assertRaisesRegex(release.ReleaseError, "tested commit metadata"):
            release.publish(self.env)
        self.create.assert_not_called()

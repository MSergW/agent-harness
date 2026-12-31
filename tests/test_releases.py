"""Use real Git repositories and offline GitHub release fixtures."""

import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from core.scripts import executables, releases


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.source = root / "source repo"
        self.target = root / "target repo"
        for repo in (self.source, self.target):
            repo.mkdir()
            releases.git(repo, "init", "--template=")
        self.url = self.source.as_uri()
        releases.git(self.target, "remote", "add", "origin", self.url)
        releases.git(self.source, "config", "user.name", "Release Fixture")
        releases.git(self.source, "config", "user.email", "release-fixture@example.invalid")
        self.initial = self.commit("1.2.0", "original")
        releases.git(self.source, "tag", "-a", "v1.2.0", "-m", "annotated release")
        self.release = dict(tag_name="v1.2.0", draft=False, prerelease=False,
                            published_at="2026-01-01T00:00:00Z",
                            body=f"Notes\n\n<!-- agent-harness-tested-commit: {self.initial} -->")
        url = patch.object(releases, "URL", self.url)
        url.start()
        self.addCleanup(url.stop)
        api = patch.object(releases, "urlopen", side_effect=self.api)
        self.request = api.start()
        self.addCleanup(api.stop)

    def commit(self, version, implementation):
        (self.source / "VERSION").write_text(f"{version}\n", encoding="utf-8")
        (self.source / "implementation").write_text(implementation, encoding="utf-8")
        releases.git(self.source, "add", "--", "VERSION", "implementation")
        releases.git(self.source, "commit", "-m", implementation)
        return releases.git(self.source, "rev-parse", "HEAD")

    def api(self, request, **kwargs):
        self.assertEqual(request.full_url, releases.LATEST_URL)
        self.assertEqual(kwargs["timeout"], 15)
        return io.BytesIO(json.dumps(self.release).encode("utf-8"))

    def assert_isolated(self):
        self.assertEqual(releases.git(self.target, "for-each-ref"), "")
        self.assertFalse((self.target / ".git" / "FETCH_HEAD").exists())
        self.assertFalse((self.target / "VERSION").exists())

    def test_latest_peels_exact_tag_and_ignores_branch_and_unpublished_higher_tag(self):
        higher = self.commit("2.0.0", "unpublished")
        releases.git(self.source, "tag", "v2.0.0")
        releases.git(self.source, "branch", "v1.2.0", higher)
        self.assertEqual(releases.fetch(self.target), ("1.2.0", self.initial))
        self.assertEqual(releases.fetch(self.target, "latest"), ("1.2.0", self.initial))
        self.assertEqual(self.request.call_count, 2)
        self.assertEqual(releases.git(self.target, "show", f"{self.initial}:VERSION"), "1.2.0")
        self.assert_isolated()

    def test_pin_bypasses_publication_status(self):
        higher = self.commit("2.0.0", "unpublished")
        releases.git(self.source, "tag", "v2.0.0")
        self.assertEqual(releases.fetch(self.target, "2.0.0"), ("2.0.0", higher))
        self.request.assert_not_called()
        self.assert_isolated()

    def test_moved_tag_with_matching_version(self):
        moved = self.commit("1.2.0", "changed implementation")
        releases.git(self.source, "tag", "-f", "v1.2.0", moved)
        with self.assertRaisesRegex(releases.ReleaseError, "published tested commit"):
            releases.fetch(self.target)
        with self.assertRaisesRegex(releases.ReleaseError, "previously recorded commit"):
            releases.fetch(self.target, "1.2.0", {"1.2.0": self.initial})
        self.assert_isolated()

    def test_missing_tag_does_not_fall_back_to_branch_or_main(self):
        releases.git(self.source, "branch", "v1.2.0", self.initial)
        releases.git(self.source, "tag", "-d", "v1.2.0")
        with self.assertRaisesRegex(releases.ReleaseError, "Git fetch failed"):
            releases.fetch(self.target)
        self.assert_isolated()

    def test_tag_of_wrong_version(self):
        releases.git(self.source, "tag", "v2.0.0")
        with self.assertRaisesRegex(releases.ReleaseError, "does not match VERSION"):
            releases.fetch(self.target, "2.0.0")
        self.assert_isolated()

    def test_invalid_latest_metadata(self):
        for changes in (dict(draft=True), dict(prerelease=True), dict(published_at=None),
                        dict(body=None), dict(body=self.release["body"] * 2),
                        dict(tag_name="main"), dict(tag_name="v01.2.0")):
            with self.subTest(changes=changes), patch.object(self, "release", dict(self.release, **changes)):
                with self.assertRaises(releases.ReleaseError):
                    releases.fetch(self.target)
        self.assert_isolated()

    def test_invalid_pin(self):
        for version in ("", "Latest", "v1.2.0", "01.2.0", "１.2.0", "1.2.0\n", "1.2.0-rc1", "main"):
            with self.subTest(version=version), self.assertRaisesRegex(releases.ReleaseError, "bare X.Y.Z"):
                releases.fetch(self.target, version)
        self.request.assert_not_called()
        self.assert_isolated()

    def test_api_unavailable_or_rate_limited(self):
        for failure, message in (
            (URLError("offline"), "offline"),
            (HTTPError(releases.LATEST_URL, 403, "rate limited", {}, None), "HTTP 403"),
            (HTTPError(releases.LATEST_URL, 429, "rate limited", {}, None), "HTTP 429"),
        ):
            with self.subTest(failure=failure), patch.object(releases, "urlopen", side_effect=failure):
                with self.assertRaisesRegex(releases.ReleaseError, message):
                    releases.fetch(self.target)
        self.assert_isolated()

    def test_fetch_ignores_global_configuration_and_rejects_local_url_rewrite(self):
        global_config = self.target.parent / "global.gitconfig"
        rewrite = f"url.{(self.target.parent / 'other').as_uri()}.insteadOf"
        releases.git(self.target, "config", "--file", str(global_config), rewrite, self.url)
        with patch.dict(os.environ, GIT_CONFIG_GLOBAL=str(global_config), GIT_DIR=str(self.source / ".git")):
            self.assertEqual(releases.fetch(self.target, "1.2.0"), ("1.2.0", self.initial))
        releases.git(self.target, "config", rewrite, self.url)
        with self.assertRaisesRegex(releases.ReleaseError, "rewrites the official repository URL"):
            releases.fetch(self.target, "1.2.0")
        self.assert_isolated()


    def test_windows_git_is_resolved_from_absolute_path_entries(self):
        trusted = self.target.parent / "trusted"
        trusted.mkdir()
        (trusted / "git.exe").touch()
        with patch.object(executables, "os") as system, patch.object(releases.subprocess, "run") as run:
            system.name = "nt"
            system.get_exec_path.return_value = [".", "", str(trusted)]
            run.return_value.returncode = 0
            releases.git(self.target, "status")
            self.assertEqual(run.call_args.args[0][0], str(trusted / "git.exe"))

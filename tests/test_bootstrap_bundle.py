"""Run the actual recovery archive outside a checkout, without network access."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile

import test_bootstrap as fixture
from tools.bootstrap_bundle import build, FILES


class BundleTests(unittest.TestCase):
    def test_isolated_bootstrap(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "ah-bootstrap.pyz"
            build(archive)
            with zipfile.ZipFile(archive) as bundle:
                self.assertEqual(set(bundle.namelist()), set(FILES) | {"__main__.py"})
            for command in ["install", "update", "recover"]:
                result = subprocess.check_output(
                    [sys.executable, "-I", "-B", "-X", "utf8", str(archive), command, "--help"],
                    cwd=directory, text=True)
                self.assertIn(command, result)


# Exercise the packaged CLI against a disposable Git remote and release response.
class PublishedBootstrap(fixture.BootstrapCase):
    def test_latest_then_offline(self):
        metadata = self.base / "release.json"
        script = self.repo / "core/scripts/releases.py"
        url = "https://api.github.com/repos/MSergW/agent-harness/releases/latest"
        source = script.read_text(encoding="utf-8")
        self.assertIn(url, source)
        script.write_text(source.replace(url, metadata.as_uri()), encoding="utf-8")
        sha = self.tag("2.3.0")
        metadata.write_text(json.dumps(dict(
            tag_name="v2.3.0", draft=False, prerelease=False, published_at="2026-01-01T00:00:00Z",
            body=f"<!-- agent-harness-tested-commit: {sha} -->")))
        archive = self.base / "ah-bootstrap.pyz"
        runpy.run_path(str(self.repo / "tools/bootstrap_bundle.py"))["build"](archive)
        self.bootstrap = archive
        self.run_cli("install", "latest", "--clients", "codex", "--dry-run")
        self.assertFalse(self.root.exists())
        self.run_cli("install", "--clients", "codex")
        self.assertEqual((self.root / "VERSION").read_text().strip(), "2.3.0")
        self.assertIn("2.3.0", self.run_cli("update", ah=True).stdout)
        metadata.unlink()
        self.run_cli("update", ah=True, ok=False)
        self.assertEqual((self.root / ".git/HEAD").read_text().strip(), sha)

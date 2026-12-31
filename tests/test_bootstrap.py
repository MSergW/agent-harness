"""Offline fresh-install and managed-root boundaries shared with update tests."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from cli_support import directory_link, test_env

ROOT = Path(__file__).resolve().parents[1]
PYTHON = [sys.executable, "-I", "-B", "-X", "utf8"]


class BootstrapCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.home = self.base / "clean home"
        self.home.mkdir()
        self.root = self.home / ".local/share/agent-harness"
        self.private = self.root.with_name(".agent-harness")
        self.repo = self.base / "official"
        self.repo.mkdir()
        self.env = test_env(dict(HOME=str(self.home), PATH=os.environ["PATH"],
                                 GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
        for directory in ("bin", "entry", "core", "tools"):
            shutil.copytree(ROOT / directory, self.repo / directory,
                            ignore=shutil.ignore_patterns("__pycache__"))
        for name in (".gitattributes", ".gitignore"):
            shutil.copy(ROOT / name, self.repo)
        self.bootstrap = self.repo / "tools/bootstrap.py"
        releases = self.repo / "core/scripts/releases.py"
        url = "https://github.com/MSergW/agent-harness.git"
        source = releases.read_text(encoding="utf-8")
        self.assertIn(f'URL = "{url}"', source)
        releases.write_text(source.replace(url, self.repo.as_uri()), encoding="utf-8")
        self.git("init", "--quiet", "--template=")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "user.name", "Test")
        self.tag("2.2.0")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True,
                              env=self.env, capture_output=True, encoding="utf-8").stdout.strip()

    def tag(self, version):
        (self.repo / "VERSION").write_text(version + "\n", encoding="ascii")
        self.git("add", "-A")
        self.git("commit", "-m", version)
        self.git("tag", "v" + version)
        return self.git("rev-parse", "HEAD")

    def run_cli(self, *args, ah=False, ok=True, **env):
        cli = self.root / "bin/ah.py" if ah else self.bootstrap
        result = subprocess.run([*PYTHON, str(cli), *args], cwd=self.base, capture_output=True,
                                encoding="utf-8", env={**self.env, **env}, timeout=45)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result


class BootstrapTests(BootstrapCase):
    def test_preserve_abandoned_stage_without_journal(self):
        self.run_cli("install", "2.9.9", "--clients", "codex", ok=False)
        stage = self.private / "stage"
        stage.mkdir()
        (stage / "local").write_bytes(b"keep")
        for args in (("install", "2.2.0", "--clients", "codex"), ("recover",)):
            self.assertIn(str(stage), self.run_cli(*args, ok=False).stderr)
        self.assertEqual((stage / "local").read_bytes(), b"keep")

    def test_reject_changed_origin(self):
        self.run_cli("install", "2.2.0", "--clients", "codex")
        subprocess.run(["git", "-C", self.root, "remote", "set-url", "origin", "other"],
                       env=self.env, check=True, capture_output=True)
        self.run_cli("update", "2.2.0", ok=False)

    def test_preview_install_then_add_client_and_update(self):
        command = ("install", "2.2.0", "--clients", "codex")
        preview = self.run_cli(*command, "--dry-run")
        profile = self.home / ".codex/agents/ah-reviewer.toml"
        skill = self.home / ".agents/skills/agent-harness"
        for path in (self.root, profile, skill):
            self.assertIn(str(path), preview.stdout)
        self.assertEqual(list(self.home.iterdir()), [])
        self.run_cli(*command)
        self.assertEqual(skill.resolve(), self.root / "entry")
        self.assertIn(self.root.as_posix(), profile.read_text(encoding="utf-8"))
        self.assertFalse((self.home / ".claude").exists())
        self.run_cli("install", "--clients", "claude", ah=True)
        other = self.home / ".claude/agents/ah-reviewer.md"
        self.assertTrue(other.is_file())
        state = self.private / "state.json"
        old = state.read_bytes()
        self.assertEqual(set(json.loads(old)["clients"]), {"codex", "claude"})
        agent = self.repo / "core/agents/reviewer.md"
        with agent.open("a", encoding="utf-8") as file:
            file.write("\nUpdated reviewer\n")
        self.tag("2.3.0")
        preview = self.run_cli("update", "2.3.0", "--dry-run", ah=True)
        for label in ("2.2.0", "2.3.0", str(profile), str(other)):
            self.assertIn(label, preview.stdout)
        self.assertEqual(state.read_bytes(), old)
        self.run_cli("update", "2.3.0", ah=True)
        for path in (profile, other):
            self.assertIn("Updated reviewer", path.read_text(encoding="utf-8"))
        self.assertFalse((self.home / ".gemini").exists())
        self.assertEqual(skill.resolve(), self.root / "entry")
        before = (state.read_bytes(), profile.stat().st_mtime_ns, self.root.stat().st_ino)
        self.run_cli("update", "2.3.0", ah=True)
        self.assertEqual(before, (state.read_bytes(), profile.stat().st_mtime_ns, self.root.stat().st_ino))

    def test_reject_foreign_files_and_snapshot_root(self):
        args = ("install", "2.2.0", "--clients", "codex")
        profile = self.home / ".codex/agents/ah-reviewer.toml"
        profile.parent.mkdir(parents=True)
        profile.write_bytes(b"custom")
        self.run_cli(*args, ok=False)
        self.assertEqual(profile.read_bytes(), b"custom")
        self.assertFalse(self.root.exists())
        profile.unlink()
        (self.root / "2.2.0").mkdir(parents=True)
        self.run_cli(*args, ok=False)
        self.run_cli("update", "2.2.0", ok=False)
        self.assertEqual(list(self.root.iterdir()), [self.root / "2.2.0"])

    def test_reject_development_checkout_and_moved_root(self):
        self.run_cli("install", "2.2.0", "--clients", "codex")
        cli = self.repo / "bin/ah.py"
        result = subprocess.run([*PYTHON, cli, "update", "2.2.0"], env=self.env,
                                cwd=self.repo, capture_output=True, encoding="utf-8")
        self.assertNotEqual(result.returncode, 0)
        backup = self.base / "old"
        self.root.rename(backup)
        directory_link(self.root, backup)
        self.run_cli("update", "2.2.0", ok=False)

    def test_reject_custom_home_drift_link_and_profile_edits(self):
        codex = self.home / "custom"
        options = dict(CODEX_HOME=str(codex))
        self.run_cli("install", "2.2.0", "--clients", "codex", **options)
        self.run_cli("update", "2.2.0", ok=False)
        self.assertFalse((self.home / ".codex").exists())
        self.run_cli("update", "2.2.0", **options)
        skill = self.home / ".agents/skills/agent-harness"
        skill.rename(skill.with_name("saved"))
        directory_link(skill, self.repo / "entry")
        self.run_cli("update", "2.2.0", ok=False, **options)
        self.assertEqual(skill.resolve(), self.repo / "entry")
        skill.rename(skill.with_name("other"))
        skill.with_name("saved").rename(skill)
        profile = codex / "agents/ah-reviewer.toml"
        profile.write_bytes(b"changed")
        self.run_cli("update", "2.2.0", ok=False, **options)
        self.run_cli("install", "--clients", "claude", ah=True, ok=False, **options)
        self.assertEqual(profile.read_bytes(), b"changed")
        self.assertFalse((self.home / ".claude").exists())


    def test_bad_launcher_rejected_before_publication(self):
        self.run_cli("install", "2.2.0", "--clients", "codex")
        launcher = self.repo / "bin/ah.py"
        state = self.private / "state.json"
        original = state.read_bytes()
        launcher.unlink()
        self.tag("2.3.0")
        launcher.write_text('print("Agent Harness 1.0.0")')
        self.tag("2.4.0")
        for version in ("2.3.0", "2.4.0"):
            for options in (["--dry-run"], []):
                result = self.run_cli("update", version, *options, ok=False)
                self.assertIn("launcher", result.stderr)
                self.assertEqual(state.read_bytes(), original)
                self.assertIn("2.2.0", self.run_cli("--version", ah=True).stdout)

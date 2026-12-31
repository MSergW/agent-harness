"""Rehearse the manual migration runbook entirely inside a disposable home."""
import json
import subprocess
import sys

import test_bootstrap as fixture


class Migration(fixture.BootstrapCase):
    def test_move_legacy_tree_restore_then_retry(self):
        def run(*cmd):
            subprocess.run(cmd, check=True, env=self.env, cwd=self.home, capture_output=True)

        def hooks(checkout, directory, client, options):
            run(sys.executable, "-I", "-B", "-X", "utf8", checkout / "bin/ah.py",
                "hooks", "--clients", client, "--write", directory, *options)

        self.tag("2.3.0")
        old = self.root / "2.2.0"
        run("git", "clone", "--depth=1", "--branch", "v2.2.0", self.repo.as_uri(), old)
        self.assertTrue((old / ".git/shallow").exists())
        (old / "personal").write_text("keep")
        for i in range(4):
            snapshot = self.root / f"{i:040x}"
            snapshot.mkdir()
            (snapshot / "unknown").write_text("preserve")
        run(sys.executable, "-I", "-B", "-X", "utf8", old / "core/scripts/install.py",
            "global", "--clients", "codex,claude")
        worktree = self.home / "worktree"
        self.git("worktree", "add", "--detach", str(worktree), "v2.2.0")
        settings = {}
        for project, client, path, mode in [
            (self.repo, "codex", ".codex/hooks.json", ["--start-only"]),
            (worktree, "claude", ".claude/settings.local.json", []),
        ]:
            file = project / path
            file.parent.mkdir(exist_ok=True)
            file.write_text('{"custom": 123}')
            hooks(old, project, client, mode)
            settings[file] = (client, mode, file.read_bytes())
        backup = self.home / "backup"
        backup.mkdir()
        managed = [self.home / ".agents/skills/agent-harness", self.home / ".claude/skills/agent-harness"]
        for directory in [".codex", ".claude"]:
            managed.extend((self.home / directory / "agents").glob("ah-*"))
        self.assertEqual(len(managed), 8)
        for attempt in range(2):
            for i, path in enumerate([*managed, self.root]):
                path.rename(backup / str(i))
            self.run_cli("install", "2.3.0", "--clients", "codex,claude")
            for file, (client, mode, before) in settings.items():
                hooks(self.root, file.parent.parent, client, mode)
                expected = before.decode().replace(old.as_posix(), self.root.as_posix())
                self.assertEqual(json.loads(file.read_bytes()), json.loads(expected))
                if not attempt:
                    break  # interrupted after the first settings change
            if not attempt:
                for i, path in enumerate([*managed, self.root, self.private]):
                    path.rename(backup / f"interrupted-{i}")
                for i, path in enumerate([*managed, self.root]):
                    (backup / str(i)).rename(path)
                for file, (_, _, before) in settings.items():
                    file.write_bytes(before)
                self.assertEqual((old / "personal").read_text(), "keep")
                self.assertEqual(managed[0].resolve(), old / "entry")
        self.assertEqual(managed[0].resolve(), self.root / "entry")
        self.assertEqual((backup / "8/2.2.0/personal").read_text(), "keep")
        self.assertEqual(len(list((backup / "8").glob("*/unknown"))), 4)
        self.assertFalse((self.root / "2.2.0").exists())
        self.run_cli("update", "2.3.0", "--dry-run", ah=True)

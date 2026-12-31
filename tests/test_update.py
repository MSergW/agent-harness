"""Offline update, interruption and rollback against disposable Git releases."""
import json
import os
import shutil
import stat
import subprocess
import time

import test_bootstrap as fixture


class Updates(fixture.BootstrapCase):
    def setUp(self):
        super().setUp()
        self.profile = self.home / ".codex/agents/ah-reviewer.toml"
        self.skill = self.home / ".agents/skills/agent-harness"
        self.state = self.private / "state.json"
        self.journal = self.private / "journal.json"
        self.transaction = self.repo / "core/scripts/transaction.py"
        with (self.repo / "core/agents/reviewer.md").open("a", encoding="utf-8") as file:
            file.write("\nNew reviewer instructions\n")
        self.tag("2.3.0")

    def install(self):
        self.run_cli("install", "2.2.0", "--clients", "codex")
        if os.name != "nt":
            self.profile.chmod(0o640)

    def snapshot(self):
        return (self.root.stat().st_ino, self.skill.lstat().st_ino, self.profile.read_bytes(),
                stat.S_IMODE(self.profile.stat().st_mode), self.state.read_bytes())

    def inject(self, marker, replacement):
        # Alter only the disposable standalone driver. The fetched tags stay immutable.
        source = self.transaction.read_text(encoding="utf-8")
        self.assertEqual(source.count(marker), 1)
        self.transaction.write_text(source.replace(marker, replacement), encoding="utf-8")

    def test_desktop_metadata_after_clean_install(self):
        self.install()
        before = self.snapshot()
        files = [self.root / name for name in (".DS_Store", "entry/Thumbs.db", "core/agents/desktop.ini")]
        for path in files:
            path.write_bytes(b"metadata")
        for args in (("2.3.0", "--dry-run"), ("2.2.0",)):
            self.run_cli("update", *args)
            self.assertEqual(self.snapshot(), before)
            for path in files:
                self.assertEqual(path.read_bytes(), b"metadata")
        self.run_cli("update", "2.3.0")
        self.assertEqual(json.loads(self.state.read_bytes())["version"], "2.3.0")
        self.assertFalse((self.private / "previous").exists())
        self.assertFalse(self.journal.exists())

    def test_tracked_desktop_file_in_release_is_rejected(self):
        self.install()
        before = self.snapshot()
        (self.repo / "entry/.DS_Store").write_bytes(b"tracked")
        self.git("add", "-f", "entry/.DS_Store")
        self.tag("2.4.0")
        for options in (["--dry-run"], []):
            self.assertIn(".DS_Store", self.run_cli("update", "2.4.0", *options, ok=False).stderr)
            self.assertEqual(self.snapshot(), before)

    def test_desktop_file_links_rejected_before_git(self):
        self.install()
        releases = self.repo / "core/scripts/releases.py"
        with releases.open("a", encoding="utf-8") as file:
            file.write('\ndef git(*args): raise AssertionError("unexpected Git call")\n')
        outside = self.base / "outside"
        outside.write_bytes(b"keep")
        metadata = self.root / "entry/desktop.ini"
        os.link(outside, metadata)
        self.assertIn(str(metadata), self.run_cli("update", "2.3.0", ok=False).stderr)
        metadata.unlink()
        fixture.directory_link(metadata, self.repo)
        self.assertIn(str(metadata), self.run_cli("update", "2.3.0", ok=False).stderr)
        self.assertEqual(outside.read_bytes(), b"keep")

    def test_redirected_git_directory_stops_before_index_lookup(self):
        self.install()
        releases = self.repo / "core/scripts/releases.py"
        with releases.open("a", encoding="utf-8") as file:
            file.write('\ndef git(*args): raise AssertionError("unexpected Git call")\n')
        git_dir = self.root / ".git"
        saved = self.base / "saved-git"
        git_dir.rename(saved)
        fixture.directory_link(git_dir, saved)
        result = self.run_cli("update", "2.3.0", "--dry-run", ok=False)
        self.assertIn(f"unexpected file: {git_dir}", result.stderr)
        self.assertNotIn("unexpected Git call", result.stderr)

    def test_round_trip_keeps_link_and_project_settings(self):
        self.install()
        link = self.skill.lstat().st_ino
        previous = self.profile.read_bytes()
        settings = self.home / ".codex/hooks.json"
        settings.write_bytes(b'{"custom": 9}\n')
        for version in ("2.3.0", "2.2.0", "2.3.0"):
            self.run_cli("update", version, ah=version == "2.2.0")
            self.assertEqual(json.loads(self.state.read_bytes())["version"], version)
            self.assertEqual(self.skill.lstat().st_ino, link)
            self.assertEqual(self.skill.resolve(), self.root / "entry")
            self.assertEqual(settings.read_bytes(), b'{"custom": 9}\n')
            self.assertFalse((self.home / ".claude").exists())
            self.assertEqual(previous == self.profile.read_bytes(), version == "2.2.0")
            self.assertFalse(self.journal.exists())
            self.assertFalse((self.private / "previous").exists())
            self.assertFalse((self.private / "stage").exists())
            self.assertTrue((self.root / ".git/shallow").is_file())
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE(self.profile.stat().st_mode), 0o640)

    def test_return_from_pin_without_update_command(self):
        self.install()
        standalone = self.bootstrap.read_bytes()
        self.bootstrap.unlink()
        with (self.repo / "core/agents/reviewer.md").open("a", encoding="utf-8") as file:
            file.write("\nLegacy profile\n")
        (self.repo / "bin/ah.py").write_text(
            'import sys\nif sys.argv[1:] != ["--version"]:\n    raise SystemExit("unknown command")\n'
            'print("Agent Harness 2.1.0")\n')
        self.tag("2.1.0")
        self.bootstrap.write_bytes(standalone)
        self.run_cli("update", "2.1.0", ah=True)
        self.assertFalse((self.root / "tools/bootstrap.py").exists())
        self.assertIn("unknown command", self.run_cli("update", "2.3.0", ah=True, ok=False).stderr)
        self.run_cli("add", "--clients", "claude")
        claude = self.home / ".claude/agents/ah-reviewer.md"
        self.assertIn("claude", json.loads(self.state.read_bytes())["clients"])
        self.assertIn("Legacy profile", claude.read_text(encoding="utf-8"))
        self.run_cli("update", "2.3.0")
        self.assertEqual(set(json.loads(self.state.read_bytes())["clients"]), {"codex", "claude"})
        self.assertNotIn("Legacy profile", claude.read_text(encoding="utf-8"))
        self.assertIn("2.3.0", self.run_cli("--version", ah=True).stdout)

    def test_failed_or_interrupted_profile_publication(self):
        self.install()
        before = self.snapshot()
        metadata = self.root / "entry/.DS_Store"
        metadata.write_bytes(b"original")
        marker = '_write(dst, data, record["profiles"][name][1] if before is not None else None)'
        self.inject(marker, marker + '\n                raise OSError("injected partial write")')
        result = self.run_cli("update", "2.3.0", ok=False)
        self.assertIn("injected partial write", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(metadata.read_bytes(), b"original")
        self.assertFalse(self.journal.exists())

        self.inject('raise OSError("injected partial write")', 'os._exit(52)')
        self.assertEqual(self.run_cli("update", "2.3.0", ok=False).returncode, 52)
        self.assertTrue(self.journal.exists())
        self.assertNotEqual(self.profile.read_bytes(), before[2])
        self.run_cli("update", "2.3.0", ok=False)
        self.run_cli("recover")
        self.run_cli("recover")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(metadata.read_bytes(), b"original")

    def test_interrupted_first_install(self):
        self.inject("install._link_entry(link)", "install._link_entry(link)\n                os._exit(51)")
        result = self.run_cli("install", "2.2.0", "--clients", "codex", ok=False)
        self.assertEqual(result.returncode, 51)
        self.assertTrue(self.skill.is_dir())
        self.run_cli("recover")
        for path in (self.skill, self.profile, self.root, self.state, self.journal):
            self.assertFalse(os.path.lexists(path), path)
        self.inject("os._exit(51)", "pass")
        self.install()

    def test_recovery_between_renames(self):
        self.install()
        before = self.snapshot()
        self.inject("_move(root, previous)", "_move(root, previous)\n                os._exit(53)")
        self.assertEqual(self.run_cli("update", "2.3.0", ok=False).returncode, 53)
        self.assertFalse(self.root.exists())
        self.run_cli("recover")
        self.assertEqual(self.snapshot(), before)

    def test_interrupted_cleanup_keeps_new_install_and_unknown_files(self):
        self.install()
        (self.root / "Thumbs.db").write_bytes(b"recorded")
        self.inject("    _remove_recorded(tree, remaining)", '    (tree / "VERSION").unlink()\n    os._exit(55)')
        self.assertEqual(self.run_cli("update", "2.3.0", ok=False).returncode, 55)
        after = self.snapshot()
        self.assertEqual(json.loads(after[-1])["version"], "2.3.0")
        self.inject('(tree / "VERSION").unlink()\n    os._exit(55)', "_remove_recorded(tree, remaining)")
        added = self.private / "previous" / "unknown"
        added.write_bytes(b"keep")
        self.run_cli("recover", ok=False)
        self.assertEqual(added.read_bytes(), b"keep")
        added.unlink()
        metadata = added.parent / "Thumbs.db"
        metadata.write_bytes(b"changed")
        self.run_cli("recover", ok=False)
        self.assertEqual(metadata.read_bytes(), b"changed")
        metadata.write_bytes(b"recorded")
        self.run_cli("recover")
        self.assertFalse(added.parent.exists())
        self.assertFalse(self.journal.exists())
        self.assertEqual(self.snapshot(), after)

    def test_file_arriving_after_cleanup_validation_survives(self):
        self.install()
        marker = "    _remove_recorded(tree, remaining)"
        self.inject(marker, '    (tree / "entry" / "new").write_bytes(b"keep")\n' + marker)
        result = self.run_cli("update", "2.3.0", ok=False)
        added = self.private / "previous" / "entry" / "new"
        self.assertIn("recover", result.stderr)
        self.assertIn(str(self.private / "previous"), result.stderr)
        self.assertEqual(added.read_bytes(), b"keep")
        self.assertTrue(self.journal.exists())
        self.assertEqual(json.loads(self.state.read_bytes())["version"], "2.3.0")
        added.unlink()
        self.inject('    (tree / "entry" / "new").write_bytes(b"keep")\n', "")
        self.run_cli("recover")
        self.assertFalse(self.journal.exists())

    def test_client_directory_redirected_during_installer(self):
        self.install()
        before = self.snapshot()
        outside = self.home / "outside"
        shutil.copytree(self.profile.parent, outside)
        marker = "scratch = install.client_paths(tmp)"
        self.inject(marker, f'''folder = paths["agents"]["codex"]
        folder.rename(folder.with_name("saved"))
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction({str(outside)!r}, str(folder))
        else:
            folder.symlink_to({str(outside)!r}, target_is_directory=True)
        {marker}''')
        self.run_cli("update", "2.3.0", ok=False)
        self.assertEqual((outside / self.profile.name).read_bytes(), before[2])
        self.assertTrue(self.journal.exists())
        folder = self.profile.parent
        if os.name == "nt":
            folder.rmdir()
        else:
            folder.unlink()
        folder.with_name("saved").rename(folder)
        self.run_cli("recover")
        self.assertEqual(self.snapshot(), before)

    def test_recovery_rejects_replaced_client_directory(self):
        self.install()
        before = self.snapshot()
        marker = "_install(root, private, record)\n"
        self.inject(marker, marker + "        os._exit(54)\n")
        self.assertEqual(self.run_cli("update", "2.3.0", ok=False).returncode, 54)
        new = self.profile.read_bytes()
        folder = self.profile.parent
        saved = folder.with_name("saved")
        folder.rename(saved)
        shutil.copytree(saved, folder)
        self.run_cli("recover", ok=False)
        self.assertEqual(self.profile.read_bytes(), new)
        folder.rename(folder.with_name("replacement"))
        saved.rename(folder)
        self.run_cli("recover")
        self.assertEqual(self.snapshot(), before)

    def test_missing_tag_and_local_checkout_changes(self):
        self.install()
        before = self.snapshot()
        self.run_cli("update", "2.9.9", ok=False)
        self.assertEqual(self.snapshot(), before)
        (self.root / ".DS_Store").write_bytes(b"metadata")
        for path in (self.root / ".env", self.root / "entry/SKILL.md", self.root / "entry/local",
                     self.root / ".git/objects/.DS_Store", self.root / "entry/.DS_Store.bak",
                     self.root / "entry/Desktop.ini"):
            saved = path.read_bytes() if path.exists() else None
            path.write_bytes(b"keep")
            self.run_cli("update", "2.3.0", ok=False)
            self.assertEqual(path.read_bytes(), b"keep")
            self.assertEqual(self.snapshot(), before)
            if saved is not None:
                path.write_bytes(saved)
            else:
                path.unlink()

    def test_recovery_preserves_edits_and_retries(self):
        self.install()
        before = self.snapshot()
        self.inject("_install(root, private, record)\n", "_install(root, private, record)\n        os._exit(54)\n")
        self.assertEqual(self.run_cli("update", "2.3.0", ok=False).returncode, 54)
        new = self.profile.read_bytes()
        self.profile.write_bytes(b"edited")
        self.run_cli("recover", ok=False)
        self.assertEqual(self.profile.read_bytes(), b"edited")
        self.assertTrue(self.journal.exists())
        self.profile.write_bytes(new)
        self.run_cli("recover")
        self.assertEqual(self.snapshot(), before)

    def test_incompatible_hooks_fail_before_publication(self):
        self.install()
        before = self.snapshot()
        script = self.repo / "core/scripts/install.py"
        script.write_text(script.read_text(encoding="utf-8").replace(" session-start", " changed-event"),
                          encoding="utf-8")
        self.tag("2.4.0")
        self.assertIn("hook", self.run_cli("update", "2.4.0", ok=False).stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.journal.exists())

    def test_competing_operation(self):
        self.install()
        ready = self.home / "ready"
        self.inject('record = _snapshot(private, old, new)', f'''Path({str(ready)!r}).touch()
    import time
    while Path({str(ready)!r}).exists():
        time.sleep(0.05)
    record = _snapshot(private, old, new)''')
        proc = subprocess.Popen([*fixture.PYTHON, self.bootstrap,
                                 "update", "2.3.0"], cwd=self.home, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            end = time.monotonic() + 15
            while proc.poll() is None and not ready.exists() and time.monotonic() < end:
                time.sleep(0.05)
            self.assertTrue(ready.exists())
            self.run_cli("recover", ok=False)
        finally:
            ready.unlink(missing_ok=True)
            out, err = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 0, (out, err))
        self.assertEqual(json.loads(self.state.read_bytes())["version"], "2.3.0")

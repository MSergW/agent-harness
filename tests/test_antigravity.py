"""Managed Antigravity permissions in a disposable home and local Git remote."""
import json
import os
import runpy
import stat
import subprocess
import sys
import unittest

import test_bootstrap as fixture


class AntigravityInstall(fixture.BootstrapCase):
    def setUp(self):
        super().setUp()
        self.settings = self.home / ".gemini/config/config.json"
        self.language = self.home / ".config/agent-harness/language"
        self.rules = [f"read_file({path})" for path in
                      (self.language, self.root / "bin", self.root / "core", self.root / "VERSION")]
        self.command = ("install", "2.2.0", "--clients", "antigravity")
        self.repair = ("add", "--clients", "antigravity")

    def test_platform_and_selection(self):
        preview = self.run_cli(*self.command, "--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])
        self.run_cli(*self.command)
        if sys.platform != "darwin":
            self.assertNotIn("read_file(", preview.stdout)
            self.assertFalse(self.settings.exists())
            return
        for rule in self.rules:
            self.assertIn(rule, preview.stdout)
        self.assertEqual(json.loads(self.settings.read_bytes()),
                         {"userSettings": {"globalPermissionGrants": {"allow": self.rules}}})
        self.assertEqual(stat.S_IMODE(self.settings.stat().st_mode), 0o600)
        self.assertFalse(self.language.exists())
        self.settings.unlink()
        self.run_cli("install", "--clients", "claude", ah=True)
        self.tag("2.3.0")
        self.run_cli("update", "2.3.0", ah=True)
        self.assertFalse(self.settings.exists())
        self.run_cli("install", "--clients", "all", ah=True)
        self.assertTrue(self.settings.is_file())

    @unittest.skipUnless(sys.platform == "darwin", "macOS permissions")
    def test_merge_and_repeat(self):
        self.language.parent.mkdir(parents=True)
        self.language.write_bytes(b"reply=English")
        self.settings.parent.mkdir(parents=True)
        grants = {"deny": ["secret"], "allow": ["read_file(/elsewhere)", self.rules[1]]}
        config = {"other": 1.125, "userSettings": {"theme": "dark", "globalPermissionGrants": grants}}
        original = json.dumps(config).encode()
        self.settings.write_bytes(original)
        self.settings.chmod(0o640)
        preview = self.run_cli(*self.command, "--dry-run")
        self.assertNotIn("secret", preview.stdout + preview.stderr)
        self.assertNotIn(self.rules[1], preview.stdout)
        self.assertIn(self.rules[0], preview.stdout)
        self.assertEqual(self.settings.read_bytes(), original)
        result = self.run_cli(*self.command)
        self.assertNotIn("secret", result.stdout + result.stderr)
        grants["allow"].extend([self.rules[0], *self.rules[2:]])
        self.assertEqual(json.loads(self.settings.read_bytes()), config)
        self.assertEqual(stat.S_IMODE(self.settings.stat().st_mode), 0o640)
        # Repeating the request leaves even user formatting intact.
        self.settings.write_bytes(json.dumps(config).encode())
        before = self.settings.stat()
        result = self.run_cli(*self.repair)
        self.assertNotIn("read_file(", result.stdout)
        self.assertEqual(self.settings.stat().st_ino, before.st_ino)
        self.assertEqual(self.settings.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(self.settings.read_bytes(), json.dumps(config).encode())

    @unittest.skipUnless(sys.platform == "darwin", "macOS permissions")
    def test_invalid_settings_before_install(self):
        self.settings.parent.mkdir(parents=True)
        for data in (b'{', b'null', b'{"secret": 1, "secret": 2}', b'{"secret": NaN}',
                     b'{"secret":1e999999999999999999999}', b'{"secret":0.1234567890123456789}',
                     b'{"userSettings":null}',
                     b'{"userSettings":{"globalPermissionGrants":null}}',
                     b'{"userSettings":{"globalPermissionGrants":{"allow":null}}}',
                     b'{"userSettings":{"globalPermissionGrants":{"allow":["secret",2]}}}'):
            with self.subTest(data=data):
                self.settings.write_bytes(data)
                result = self.run_cli(*self.command, ok=False)
                self.assertIn(str(self.settings), result.stderr)
                self.assertNotIn("secret", result.stdout + result.stderr)
                self.assertEqual(self.settings.read_bytes(), data)
                self.assertFalse(self.root.exists())
                self.assertFalse((self.settings.parent / "agents").exists())

    @unittest.skipUnless(sys.platform == "darwin", "macOS permissions")
    def test_unsafe_targets(self):
        outside = self.base / "outside"
        outside.write_bytes(b"{}")
        for path in (self.settings, self.language):
            path.parent.mkdir(parents=True)
            path.symlink_to(outside)
            self.run_cli(*self.command, ok=False)
            path.unlink()
            os.link(outside, path)
            self.run_cli(*self.command, ok=False)
            path.unlink()
            path.mkdir()
            self.run_cli(*self.command, ok=False)
            path.rmdir()
            path.parent.rmdir()
            path.parent.symlink_to(self.base)
            self.run_cli(*self.command, ok=False)
            path.parent.unlink()
        self.assertEqual(outside.read_bytes(), b"{}")
        for suffix in ("*", "?", "[1]", "(extra)", "{a,b}", "\n"):
            home = self.base / ("home" + suffix)
            home.mkdir()
            result = self.run_cli(*self.command, ok=False, HOME=str(home))
            self.assertIn("unsafe home", result.stderr)
            self.assertEqual(list(home.iterdir()), [])
        self.assertFalse(self.root.exists())

    @unittest.skipUnless(sys.platform == "darwin", "macOS permissions")
    def test_concurrent_change_before_replace_and_retry(self):
        self.settings.parent.mkdir(parents=True)
        self.language.parent.mkdir(parents=True)
        self.settings.write_bytes(b'{"secret": true}')
        transaction = self.repo / "core/scripts/transaction.py"
        source = transaction.read_text(encoding="utf-8")
        marker = "            recheck()"
        self.assertEqual(source.count(marker), 1)
        for edit in ('path.write_bytes(b\'{"other": 2}\')', 'path.chmod(0o600)',
                     'Path("replacement").replace(path)', 'path.unlink()',
                     f'Path({str(self.language)!r}).mkdir()'):
            with self.subTest(edit=edit):
                self.settings.write_bytes(b'{"secret": true}')
                self.settings.chmod(0o640)
                replacement = self.settings.with_name("replacement")
                replacement.write_bytes(self.settings.read_bytes())
                replacement.chmod(0o640)
                replacement_id = replacement.stat().st_ino
                transaction.write_text(source.replace(marker, "            " + edit + "\n" + marker),
                                       encoding="utf-8")
                result = self.run_cli(*(self.repair if self.root.exists() else self.command), ok=False)
                self.assertIn("ah-bootstrap.pyz add --clients antigravity", result.stderr)
                self.assertNotIn("secret", result.stderr + result.stdout)
                self.assertFalse((self.private / "journal.json").exists())
                self.assertTrue((self.settings.parent / "agents/ah-reviewer.md").is_file())
                if edit == "path.unlink()":
                    self.assertFalse(self.settings.exists())
                else:
                    self.assertEqual(self.settings.read_bytes(), b'{"other": 2}' if "write_bytes" in edit
                                     else b'{"secret": true}')
                    if "chmod" in edit:
                        self.assertEqual(stat.S_IMODE(self.settings.stat().st_mode), 0o600)
                    if "replace" in edit:
                        self.assertEqual(self.settings.stat().st_ino, replacement_id)
        self.language.rmdir()
        transaction.write_text(source, encoding="utf-8")
        self.run_cli(*self.repair)
        self.assertTrue(json.loads(self.settings.read_bytes())["secret"])

    @unittest.skipUnless(sys.platform == "darwin", "macOS permissions")
    def test_interrupted_pin_then_current_archive_repair(self):
        # The pinned release has no standalone updater. Only the current archive can repair.
        source = self.bootstrap.read_bytes()
        self.bootstrap.unlink()
        self.tag("2.1.0")
        self.bootstrap.write_bytes(source)
        archive = self.base / "ah-bootstrap.pyz"
        runpy.run_path(str(self.repo / "tools/bootstrap_bundle.py"))["build"](archive)
        marker = b"            publish()"
        self.assertEqual(source.count(marker), 1)
        self.bootstrap.write_bytes(source.replace(marker, b"            os._exit(51)"))
        result = self.run_cli("install", "2.1.0", "--clients", "antigravity", ok=False)
        self.assertEqual(result.returncode, 51)
        self.assertFalse((self.root / "tools/bootstrap.py").exists())
        self.assertFalse(self.settings.exists())
        self.assertFalse((self.private / "journal.json").exists())
        self.bootstrap = archive
        self.run_cli(*self.repair)
        self.assertEqual(json.loads(self.settings.read_bytes())["userSettings"]["globalPermissionGrants"]
                         ["allow"], self.rules)

    @unittest.skipUnless(sys.platform == "darwin", "macOS permissions")
    def test_refuse_acl_and_group_changes(self):
        self.settings.parent.mkdir(parents=True)
        self.settings.write_bytes(b"{}")
        for path in (self.settings, self.settings.parent):
            subprocess.run(["/bin/chmod", "+a", "everyone deny write", path], check=True)
            result = self.run_cli(*self.command, ok=False)
            self.assertIn("ACL", result.stderr)
            subprocess.run(["/bin/chmod", "-N", path], check=True)
        group = next((gid for gid in os.getgroups() if gid != self.settings.stat().st_gid), None)
        if group is not None:
            os.chown(self.settings, -1, group)
            result = self.run_cli(*self.command, ok=False)
            self.assertIn("group", result.stderr)
            self.assertEqual(self.settings.stat().st_gid, group)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.settings.read_bytes(), b"{}")

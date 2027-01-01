"""Project-local Claude notice installation, upgrades and rollback."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path, PurePosixPath
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
import install


class NoticeInstall(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dst = self.root / ".claude/settings.local.json"
        self.write = ("--clients", "claude", "--write", str(self.root))
        mac = patch.object(sys, "platform", "darwin")
        mac.start()
        self.addCleanup(mac.stop)
        home = PurePosixPath("/opt/Agent Harness")
        checkout = patch.multiple(install, WINDOWS=False, PYTHON="python3 -I -B",
                                  HOME_KERNEL=home, GUARD_SCRIPT=home / "core/hooks/guard.py")
        checkout.start()
        self.addCleanup(checkout.stop)

    def cli(self, *args):
        out, err = StringIO(), StringIO()
        with patch.object(sys, "argv", ["install.py", "hooks", *args]), redirect_stdout(out), redirect_stderr(err):
            install.main()
        return out.getvalue(), err.getvalue()

    def settings(self):
        return json.loads(self.dst.read_text(encoding="utf-8"))

    def test_preview_write_and_reinstall(self):
        plain, _ = self.cli("--clients", "claude")
        preview, warning = self.cli("--clients", "claude", "--notices")
        self.assertIn("headless", warning)
        expected = json.loads(plain)
        expected["hooks"]["PreToolUse"].append({
            "matcher": "^(Agent|Bash)$",
            "hooks": [{"type": "command", "timeout": 35,
                       "command": '/usr/bin/python3 -I -B -X utf8 "/opt/Agent Harness/core/hooks/attempt.py"'}],
        })
        self.assertEqual(json.loads(preview), expected)
        self.cli(*self.write, "--notices", "--dry-run")
        self.assertFalse(self.dst.parent.exists())
        for options in [("--notices",), ("--notices",), ()]:
            self.cli(*self.write, *options)
            self.assertEqual(self.settings(), expected)
        self.cli(*self.write, "--no-notices", "--dry-run")
        self.assertEqual(self.settings(), expected)
        self.cli(*self.write, "--no-notices")
        self.cli(*self.write)
        self.assertEqual(self.settings(), json.loads(plain))

    def test_coordinate_includes_notices_and_explicit_downgrade(self):
        preview, warning = self.cli("--clients", "claude", "--coordinate")
        self.assertIn("headless", warning)
        self.assertIn("project-wide", warning)
        expected = install.render_hook_config("claude", notices=True)
        expected["hooks"]["SessionStart"].append({
            "hooks": [{"type": "command", "timeout": 5,
                       "command": '/usr/bin/python3 -I -B -X utf8 "/opt/Agent Harness/core/hooks/coordinate.py"'}],
        })
        self.assertEqual(json.loads(preview), expected)
        self.assertEqual(install.render_hook_config("claude", coordinate=True), expected)
        self.cli(*self.write, "--coordinate", "--dry-run")
        self.assertFalse(self.dst.parent.exists())
        self.cli(*self.write, "--notices")
        for options in [("--coordinate",), ("--coordinate",), ()]:
            self.cli(*self.write, *options)
            self.assertEqual(self.settings(), expected)
        self.cli(*self.write, "--notices")
        self.cli(*self.write)
        self.assertEqual(self.settings(), install.render_hook_config("claude", notices=True))

    def test_coordinate_move_and_rollback_preserve_custom_start(self):
        old = PurePosixPath('/old/Тест $HOME "quoted" `id`')
        with patch.multiple(install, HOME_KERNEL=old, GUARD_SCRIPT=old / "core/hooks/guard.py"):
            self.cli(*self.write, "--coordinate")
        settings = self.settings()
        start = settings["hooks"]["SessionStart"]
        start[0]["hooks"][0]["timeout"] = 17
        coordinate = start[-1]
        entry, = coordinate["hooks"]
        custom = {"hooks": [dict(entry, timeout=9)]}
        start.extend([custom, coordinate])
        self.dst.write_text(json.dumps(settings), encoding="utf-8")
        self.cli("--write", str(self.root))
        expected = install.render_hook_config("claude", coordinate=True)
        start = expected["hooks"]["SessionStart"]
        start[0]["hooks"][0]["timeout"] = 17
        start.insert(0, custom)
        self.assertEqual(self.settings(), expected)
        start.pop()
        expected["hooks"]["PreToolUse"].pop()
        self.cli(*self.write, "--no-notices")
        self.assertEqual(self.settings(), expected)
        self.cli(*self.write, "--coordinate")
        self.cli(*self.write, "--start-only")
        del expected["hooks"]["PreToolUse"]
        self.assertEqual(self.settings(), expected)

    def test_coordinate_reinstall_requires_and_repairs_notices(self):
        self.cli(*self.write, "--coordinate")
        incomplete = self.settings()
        incomplete["hooks"]["PreToolUse"].pop()
        self.dst.write_text(json.dumps(incomplete), encoding="utf-8")
        with patch.object(sys, "platform", "linux"):
            with self.assertRaisesRegex(ValueError, "macOS"):
                self.cli(*self.write)
            self.assertEqual(self.settings(), incomplete)
        self.cli(*self.write)
        self.assertEqual(self.settings(), install.render_hook_config("claude", coordinate=True))
        with patch.object(sys, "platform", "linux"):
            self.cli(*self.write, "--no-notices")
            self.assertEqual(self.settings(), install.render_hook_config("claude"))

    def test_move_refreshes_duplicates_and_preserves_custom_settings(self):
        old = PurePosixPath('/old/Тест $HOME "quoted" `id`')
        with patch.multiple(install, HOME_KERNEL=old, GUARD_SCRIPT=old / "core/hooks/guard.py"):
            self.cli(*self.write, "--notices")
        settings = self.settings()
        groups = settings["hooks"]["PreToolUse"]
        notice = groups[-1]
        entry, = notice["hooks"]
        self.assertIn(r'\$HOME \"quoted\" \`id\`', entry["command"])
        custom = [
            dict(notice, matcher="^Agent$"),
            dict(notice, hooks=[dict(entry, timeout=60)]),
            dict(notice, hooks=[dict(entry, command=entry["command"] + " && custom")]),
            dict(notice, hooks=[dict(entry, command=entry["command"].replace(r"\$HOME", "$HOME"))]),
            dict(notice, hooks=[entry, {"type": "command", "command": "custom"}]),
        ]
        groups.extend([*custom, notice])
        settings["permissions"] = {"allow": ["Read"]}
        settings["hooks"]["SessionStart"][0]["hooks"][0]["timeout"] = 17
        self.dst.write_text(json.dumps(settings), encoding="utf-8")
        self.cli("--write", str(self.root))
        expected = install.render_hook_config("claude", notices=True)["hooks"]["PreToolUse"]
        self.assertEqual(self.settings()["hooks"]["PreToolUse"], custom + expected)
        self.cli(*self.write, "--no-notices")
        self.assertEqual(self.settings()["hooks"]["PreToolUse"], custom + expected[:1])
        self.cli(*self.write, "--notices")
        self.cli(*self.write, "--start-only")
        result = self.settings()
        self.assertEqual(result["hooks"]["PreToolUse"], custom)
        self.assertEqual(result["permissions"], settings["permissions"])
        self.assertEqual(result["hooks"]["SessionStart"][0]["hooks"][0]["timeout"], 17)

    def test_conflicts_do_not_write(self):
        for flag in ("--notices", "--no-notices", "--coordinate"):
            for clients in ([], ["--clients", "codex"], ["--clients", "claude,antigravity"]):
                with self.subTest(flag=flag, clients=clients), self.assertRaisesRegex(ValueError, "--clients claude"):
                    self.cli(*clients, flag, "--write", str(self.root))
        for flag in ("--notices", "--coordinate"):
            with self.assertRaisesRegex(ValueError, "--start-only"):
                self.cli(*self.write, flag, "--start-only")
        for flag in ("--notices", "--no-notices"):
            with self.assertRaises(SystemExit):
                self.cli(*self.write, flag, "--coordinate")
        with self.assertRaises(SystemExit):
            self.cli(*self.write, "--notices", "--no-notices")
        self.assertEqual(list(self.root.iterdir()), [])
        self.dst.parent.mkdir()
        invalid = '{"hooks":{"PreToolUse":{}}}'
        self.dst.write_text(invalid, encoding="utf-8")
        with self.assertRaises(ValueError):
            self.cli(*self.write, "--notices")
        self.assertEqual(self.dst.read_text(encoding="utf-8"), invalid)

    def test_move_matching_does_not_replace_a_custom_interpreter(self):
        with patch.multiple(install, HOME_KERNEL=PurePosixPath("/usr"),
                            GUARD_SCRIPT=PurePosixPath("/usr/core/hooks/guard.py")):
            self.cli(*self.write, "--notices")
            raw = self.dst.read_text(encoding="utf-8").replace("/usr/bin/python3", "/custom/bin/python3")
            self.dst.write_text(raw, encoding="utf-8")
            self.cli(*self.write, "--no-notices")
            self.assertIn("/custom/bin/python3", self.dst.read_text(encoding="utf-8"))

    def test_off_platform_rejects_enable_and_allows_rollback(self):
        self.cli(*self.write, "--notices")
        original = self.dst.read_bytes()
        with patch.object(sys, "platform", "linux"):
            for flags in [("--notices",), ("--coordinate",), ()]:
                with self.assertRaisesRegex(ValueError, "macOS"):
                    self.cli(*self.write, *flags)
                self.assertEqual(self.dst.read_bytes(), original)
            self.cli(*self.write, "--no-notices")
            self.assertEqual(self.settings(), install.render_hook_config("claude"))

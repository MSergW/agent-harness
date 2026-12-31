"""Language preference contract across the CLI and all SessionStart protocols."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cli_support import BIN, ah_args, test_env as isolated_env

GUARD = BIN.parent / "core/hooks/guard.py"


class LanguageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = isolated_env({"HOME": tmp.name, "PATH": os.environ["PATH"]})
        self.default = self.home / ".config/agent-harness/language"
        self.repo = self.home / "project"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], env=self.env, cwd=self.repo, check=True)

    def cli(self, *args):
        return subprocess.run(ah_args("language", *args), cwd=self.repo, env=self.env,
                              capture_output=True, encoding="utf-8")

    def check_preferences(self, expected):
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), expected)
        summary = ", ".join(f"{key}={value}" for key, value in expected.items())
        for client in ("claude", "codex", "antigravity"):
            with self.subTest(client=client):
                payload = {"workspacePaths": [str(self.repo)]} if client == "antigravity" else {"cwd": str(self.repo)}
                output = subprocess.run(
                    [sys.executable, "-I", "-B", "-X", "utf8", str(GUARD), client, "session-start"],
                    input=json.dumps(payload), cwd=self.repo, env=self.env,
                    capture_output=True, encoding="utf-8", check=True,
                ).stdout
                if client == "antigravity":
                    output = json.loads(output)["injectSteps"][0]["systemMessage"]["systemMessage"]
                self.assertIn("Branch:", output)
                lines = [line for line in output.splitlines() if line.startswith("Language")]
                self.assertEqual(lines, ["Language: " + summary] if expected else [])

    def test_default_and_duplicates(self):
        self.check_preferences({})
        self.assertFalse(self.default.parent.exists())
        self.default.parent.mkdir(parents=True)
        data = ("steps=es-419\r\n# comment\r\nnotes=हिन्दी\r\nreply=en\r\n"
                " reply = Українська # preferred\r\nreply=  \r\nreply=$(echo bad)\r\n"
                "unknown=fr\r\nmalformed\r\n").encode("utf-8-sig")
        self.default.write_bytes(data)
        self.check_preferences({"reply": "Українська", "notes": "हिन्दी", "steps": "es-419"})
        self.assertEqual(self.default.read_bytes(), data)

    def test_override_without_reply(self):
        self.default.parent.mkdir(parents=True)
        self.default.write_bytes(b"reply=en")
        self.env["AGENT_LANGUAGE_FILE"] = "~/custom file"
        override = self.home / "custom file"
        self.check_preferences({})
        override.write_bytes(b"steps=zh_Hant_TW")
        self.check_preferences({"steps": "zh_Hant_TW"})
        override.write_bytes(b"notes=Brazilian Portuguese")
        self.check_preferences({"notes": "Brazilian Portuguese"})
        override.write_bytes(b"")
        self.check_preferences({})

    def test_unusable_input(self):
        self.env["AGENT_LANGUAGE_FILE"] = str(self.home)
        self.assertEqual(json.loads(self.cli().stdout), {})
        self.default.parent.mkdir(parents=True)
        self.env["AGENT_LANGUAGE_FILE"] = str(self.default)
        self.default.write_bytes(b"reply=en\n" + b"x" * 16384)
        self.assertEqual(json.loads(self.cli().stdout), {})
        self.default.write_bytes(b"reply=fr\xff\nsteps=/private/path\nnotes=en; echo bad\nreply=" + b"x" * 65)
        self.check_preferences({})

    def test_no_arguments_allowed(self):
        result = self.cli("reply=en")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertFalse(self.default.exists())

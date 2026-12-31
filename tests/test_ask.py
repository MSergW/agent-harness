"""Offline checks for ask, with dummy credentials and no external clients."""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core/scripts"))
import ask


class AskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.store = self.root / "sessions"
        self.env = dict(PATH=str(self.root) + os.pathsep + os.environ["PATH"],
                        HOME=str(self.root), AH_ASK_DIR=str(self.store),
                        OPENAI_API_KEY="dummy", ANTHROPIC_API_KEY="dummy",
                        GEMINI_API_KEY="dummy", GOOGLE_API_KEY="dummy")

    def run_ah(self, *args, stdin="", ok=True):
        result = subprocess.run([ROOT / "bin/ah", "ask", *args], input=stdin,
                                capture_output=True, cwd=self.root, env=self.env, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result

    def fake_cli(self, name):
        path = self.root / name
        path.write_text('''#!/usr/bin/env python3
import sys, os, json
from pathlib import Path
assert os.environ.get('SECOND_OPINION_RUN') == '1'
assert not any(key.endswith("_API_KEY") for key in os.environ)
assert "snapshot" not in repr(sys.argv)
assert not Path("one.txt").exists()
provider = Path(sys.argv[0]).name
text = Path("question.txt").read_text() if provider == "agy" else sys.stdin.read()
messages = json.loads(text.split("\\n", 1)[1])
assert "snapshot" in messages[0]["content"] and "second-file" in messages[0]["content"]
if len(messages) == 1:
    answer = "round one"
else:
    assert messages[1] == {"role":"assistant", "content":"round one"}
    assert "next" in messages[2]["content"]
    answer = "round two"
if provider == "codex":
    Path("answer.txt").write_text(answer)
else:
    print(json.dumps({"result" if provider == "claude" else "response": answer}))
''')
        path.chmod(0o700)

    def test_cli_files_replay_failure_and_private_history(self):
        for provider in ask.MODELS:
            with self.subTest(provider=provider):
                self.fake_cli(provider)
                first = self.root / "one.txt"
                first.write_text("snapshot")
                (self.root / "two.txt").write_text("second-file")
                r = self.run_ah(provider, "--brief", "-", "--files", "one.txt", "two.txt", stdin="read")
                self.assertEqual(r.stdout.strip(), "round one")
                sid = re.search(r"--resume (\w+)", r.stderr)[1]
                session = self.store / (sid + ".json")
                self.assertEqual(session.stat().st_mode & 0o777, 0o600)
                saved = session.read_bytes()
                first.write_text("edited")
                self.run_ah("--resume", sid, "next", "--transport", "api", ok=False)
                self.run_ah("--resume", sid, "next", "--files", "missing", ok=False)
                self.assertEqual(saved, session.read_bytes())
                r = self.run_ah("--resume", sid, "next")
                self.assertEqual(r.stdout.strip(), "round two")
                self.assertEqual(len(json.loads(session.read_text())["messages"]), 4)

    def test_cli_error_with_verdict_keeps_resumed_history_private(self):
        fake = self.root / "agy"
        fake.write_text('''#!/usr/bin/env python3
import json, os
print(json.dumps({"status": os.environ["TEST_STATUS"], "response": os.environ["TEST_RESPONSE"]}))
''')
        fake.chmod(0o700)
        self.env.update(TEST_STATUS="SUCCESS", TEST_RESPONSE="VERDICT: BLOCK")
        first = self.run_ah("agy", "review")
        self.assertEqual(first.stdout.strip(), "VERDICT: BLOCK")
        sid = re.search(r"--resume (\w+)", first.stderr)[1]
        session = self.store / (sid + ".json")
        saved = session.read_bytes()
        self.env.update(TEST_STATUS="ERROR", TEST_RESPONSE="VERDICT: OK private-marker")
        result = self.run_ah("--resume", sid, "continue", ok=False)
        self.assertNotIn("private-marker", result.stdout + result.stderr)
        self.assertIn("agy CLI reported failure", result.stderr)
        self.assertEqual(session.read_bytes(), saved)

    def test_cli_snapshot_validates_response_before_path_rewrite(self):
        for provider, payload in [
            ("agy", {"response": {"text": "OK"}}), ("claude", {"result": ["OK"]}),
            ("agy", []), ("claude", None), ("agy", {"status": ["ERROR"], "response": "OK"}),
            ("agy", {"status": "error", "response": "OK"}), ("claude", {"is_error": True, "result": "OK"}),
        ]:
            proc = subprocess.CompletedProcess([], 0, stdout=json.dumps(payload))
            with self.subTest(provider=provider, payload=payload), patch.object(
                ask.subprocess, "run", return_value=proc
            ), self.assertRaises(ValueError):
                ask.cli(provider, None, [{"content": "review"}], 5, snapshot=Path.mkdir)

    def test_refuse_private_or_binary_files(self):
        (self.root / ".env").write_text("not-for-upload")
        (self.root / "link").symlink_to(self.root / ".env")
        (self.root / "data.bin").write_bytes(b"abc\0")
        for path in [".env", "link", "data.bin", "../test"]:
            r = self.run_ah("claude", "--brief", path, ok=False)
            self.assertNotIn("not-for-upload", r.stderr)
            self.assertIn("ah ask:", r.stderr)
        self.assertFalse(list(self.store.glob("*.json")))
        self.assertFalse(list(self.store.glob("*.lock")))

    def test_api_wire_formats(self):
        messages = [dict(role="user",content="first"),dict(role="assistant",content="prior"),
                    dict(role="user",content="next")]
        cases = {
            "codex": ("input", {"status":"completed","output":[{"content":[{"type":"output_text","text":"ok"}]}]}),
            "claude": ("messages", {"content":[{"type":"text","text":"ok"}]}),
            "agy": ("contents", {"candidates":[{"finishReason":"STOP","content":{"parts":[
                {"thought":True,"text":"hidden"},{"text":"ok"}]}}]}),
        }
        for provider, (field, response) in cases.items():
            with patch.dict(os.environ,self.env), patch("urllib.request.build_opener") as opener:
                opener.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
                self.assertEqual(ask.api(provider,"model",messages,5,120),"ok")
                req = opener.return_value.open.call_args.args[0]
                self.assertNotIn("dummy",req.full_url)
                self.assertNotIn(b"dummy",req.data)
                wire = json.loads(req.data)[field]
                self.assertEqual(wire[1]["role"],"model" if provider=="agy" else "assistant")
                self.assertIn("prior", str(wire[1]))
                self.assertIn("next", str(wire[2]))

    def test_credential_error_is_actionable_without_echo(self):
        error = {"error":{"message":"private input", "details":[{"reason":"API_KEY_INVALID"}]}}
        with patch.dict(os.environ,self.env), patch("urllib.request.build_opener") as opener:
            opener.return_value.open.side_effect = HTTPError("https://example.test",400,"",{},
                                                             io.BytesIO(json.dumps(error).encode()))
            with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY") as exc:
                ask.api("agy","model",[],5,120)
            self.assertNotIn("private input",str(exc.exception))

    def test_key_file_permissions(self):
        key = self.root / "api-keys.env"
        key.write_text("export GOOGLE_API_KEY='fixture'\n")
        with patch.dict(os.environ, {"AGENT_HARNESS_API_KEYS_FILE":str(key)}, clear=True):
            key.chmod(0o644)
            with self.assertRaises(ValueError):
                ask.api_key("agy")
            key.chmod(0o600)
            self.assertEqual(ask.api_key("agy"),"fixture")

    def test_project_filters(self):
        (self.root / ".harness").mkdir()
        (self.root / ".harness/settings.json").write_text('{"secret_paths":["sensitive/*"], "review_exclude":["logs"]}')
        for file in ("logs/out.txt","sensitive/key.txt","_DOCS/report.md","specialists/role/memory/card.md"):
            path = self.root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("hidden")
            result = self.run_ah("codex","--brief",file,ok=False)
            self.assertIn("excluded",result.stderr)

    def test_malformed_key_not_printed(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY":"fake\nprivate"}):
            with self.assertRaisesRegex(ValueError,"invalid OPENAI_API_KEY") as ex:
                ask.api("codex","model",[],5,100)
            self.assertNotIn("private", str(ex.exception))

    def test_gemini_key_precedes_google_alias(self):
        key = self.root / "provider.env"
        key.write_text("GOOGLE_API_KEY=alternate\nGEMINI_API_KEY=primary\n")
        key.chmod(0o600)
        with patch.dict(os.environ, {"AGENT_HARNESS_API_KEYS_FILE":str(key)}, clear=True):
            self.assertEqual(ask.api_key("agy"),"primary")

    def test_invalid_exclusion_settings_stop_file_selection(self):
        config = self.root / ".harness/settings.json"
        config.parent.mkdir()
        for value in ('{"secret_paths":["private"],"secret_paths":[]}', '[]', '{"review_exclude":[""]}'):
            config.write_text(value)
            with self.assertRaises(ValueError):
                ask.exclusions(self.root)

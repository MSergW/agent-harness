"""Offline checks for ask, with dummy credentials and no external clients."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from cli_support import ah_args, directory_link, fake_provider, test_env
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core/scripts"))
import ask


class AskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ah & test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.store = self.root / "sessions"
        self.env = test_env(dict(PATH=str(self.root) + os.pathsep + os.environ["PATH"],
                        HOME=str(self.root), AH_ASK_DIR=str(self.store),
                        OPENAI_API_KEY="dummy", ANTHROPIC_API_KEY="dummy",
                        GEMINI_API_KEY="dummy", GOOGLE_API_KEY="dummy"))

    def run_ah(self, *args, stdin="", ok=True):
        result = subprocess.run(ah_args("ask", *args), input=stdin,
                                capture_output=True, cwd=self.root, env=self.env, encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result

    def fake_cli(self, name):
        path = self.root / name
        fake_provider(path, '''#!/usr/bin/env python3
import sys, os, json
from pathlib import Path
assert os.environ.get('SECOND_OPINION_RUN') == '1'
assert not any(key.endswith("_API_KEY") for key in os.environ)
assert "snapshot" not in repr(sys.argv)
assert not Path("one.txt").exists()
provider = Path(sys.argv[0]).stem
text = Path("question.txt").read_text(encoding="utf-8") if provider == "agy" else sys.stdin.read()
messages = json.loads(text.split("\\n", 1)[1])
assert "snapshot Привіт" in messages[0]["content"] and "second-file" in messages[0]["content"]
if len(messages) == 1:
    answer = "round one"
else:
    assert messages[1] == {"role":"assistant", "content":"round one"}
    assert "next" in messages[2]["content"]
    answer = "round two"
    if len(messages) == 5:
        assert messages[3] == {"role":"assistant", "content":"round two"}
        assert "new-attachment" in messages[4]["content"]
        answer = "round three"
if provider == "codex":
    Path("answer.txt").write_text(answer)
else:
    print(json.dumps({"result" if provider == "claude" else "response": answer}))
''')

    def test_windows_provider_uses_only_absolute_directories_and_bypasses_cmd(self):
        node = self.root / "node.exe"
        native = self.root / "codex.exe"
        shim = self.root / "codex.cmd"
        script = self.root / "codex.js"
        node.touch()
        script.touch()
        with patch.dict(os.environ, {"PATH": os.pathsep.join((".", "", str(self.root)))}):
            shim.write_text('"%_prog%" "%dp0%\\codex.js" %*')
            self.assertEqual(ask.windows_provider("codex"), [str(node), str(script)])
            shim.write_text("echo unsupported")
            with self.assertRaises(ValueError):
                ask.windows_provider("codex")
            native.touch()
            self.assertEqual(ask.windows_provider("codex"), [str(native)])

    def test_cli_files_replay_failure_and_private_history(self):
        for provider in ask.MODELS:
            with self.subTest(provider=provider):
                self.fake_cli(provider)
                first = self.root / "one.txt"
                first.write_text("snapshot Привіт", encoding="utf-8")
                (self.root / "two.txt").write_text("second-file")
                r = self.run_ah(provider, "--brief", "-", "--files", "one.txt", "two.txt", stdin="read")
                self.assertEqual(r.stdout.strip(), "round one")
                sid = re.search(r"--resume (\w+)", r.stderr)[1]
                session = self.store / (sid + ".json")
                ask.private_file(session)
                saved = session.read_bytes()
                first.write_text("edited")
                self.run_ah("--resume", sid, "next", "--transport", "api", ok=False)
                self.run_ah("--resume", sid, "next", "--files", "missing", ok=False)
                self.assertEqual(saved, session.read_bytes())
                r = self.run_ah("--resume", sid, "next")
                self.assertEqual(r.stdout.strip(), "round two")
                self.assertEqual(len(json.loads(session.read_text(encoding="utf-8"))["messages"]), 4)
                (self.root / "fix.txt").write_text("new-attachment")
                r = self.run_ah("--resume", sid, "apply fix", "--files", "fix.txt")
                self.assertEqual(r.stdout.strip(), "round three")
                history = json.loads(session.read_text(encoding="utf-8"))["messages"]
                self.assertEqual(len(history), 6)
                self.assertIn("new-attachment", history[4]["content"])

    def test_fresh_cli_does_not_send_saved_conversation(self):
        fake_provider(self.root / "claude", '''#!/usr/bin/env python3
import json, sys
print(json.dumps({"result": sys.stdin.read()}))
''')
        marker = "saved-cli-conversation-marker"
        self.run_ah("claude", marker)
        session, = self.store.glob("*.json")
        saved = session.read_bytes()
        self.assertIn(marker.encode(), saved)

        fresh = self.run_ah("claude", "fresh question").stdout
        self.assertNotIn(marker, fresh)
        self.assertEqual(json.loads(fresh.split("\n", 1)[1]),
                         [{"role": "user", "content": "fresh question"}])
        self.assertEqual(session.read_bytes(), saved)

    def test_fresh_api_does_not_send_saved_conversation(self):
        marker = "saved-api-conversation-marker"
        question = "fresh question"
        response = b'{"content":[{"type":"text","text":"ok"}]}'
        with patch.dict(os.environ, self.env, clear=True), patch("urllib.request.build_opener") as opener, \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            send = opener.return_value.open
            for prompt in (marker, question):
                send.return_value = io.BytesIO(response)
                with patch.object(sys, "argv", ["ask", "claude", prompt, "--transport", "api"]):
                    ask.main()

        first, fresh = (call.args[0].data for call in send.call_args_list)
        self.assertIn(marker.encode(), first)
        self.assertNotIn(marker.encode(), fresh)
        self.assertEqual(json.loads(fresh)["messages"], [{"role": "user", "content": question}])
        saved_questions = [json.loads(path.read_bytes())["messages"][0]["content"]
                           for path in self.store.glob("*.json")]
        self.assertCountEqual(saved_questions, [marker, question])

    def test_cli_error_with_verdict_keeps_resumed_history_private(self):
        fake = self.root / "agy"
        fake_provider(fake, '''#!/usr/bin/env python3
from pathlib import Path
print(Path(__file__).with_suffix(".json").read_text())
''')
        payload = fake.with_suffix(".json")
        payload.write_text(json.dumps({"status": "SUCCESS", "response": "VERDICT: BLOCK"}))
        first = self.run_ah("agy", "review")
        self.assertEqual(first.stdout.strip(), "VERDICT: BLOCK")
        sid = re.search(r"--resume (\w+)", first.stderr)[1]
        session = self.store / (sid + ".json")
        saved = session.read_bytes()
        payload.write_text(json.dumps({"status": "ERROR", "response": "VERDICT: OK private-marker"}))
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
            ), patch.object(ask, "windows_provider", return_value=[provider]), self.assertRaises(ValueError):
                ask.cli(provider, None, [{"content": "review"}], 5, prepare_review=lambda folder: (True, False))

    def test_agy_whole_plan_stream(self):
        size = len((ask.SYSTEM + "\nreview").encode())

        def read(start=0, count=None, path="question.txt", **extra):
            params = {"Path": path}
            if start:
                params["ByteOffset"] = start
            info = dict(name="read_file", parameters=params, output="opaque")
            if count is not None:
                info["bytes_read"] = count
            return dict(event="step_update", step_update=dict(step_index=start, tool_info=info, **extra))

        def run(events, expected, *, status="SUCCESS", model="gemini-pro", ok=True):
            result = dict(status=status, response="START MIDDLE END", model="gemini-pro")
            rows = [dict(event="init", init=dict(model=model)), *events, dict(event="result", result=result)]
            proc = subprocess.CompletedProcess([], 0, stdout="\n".join(map(json.dumps, rows)))
            with patch.object(ask.subprocess, "run", return_value=proc), \
                    patch.object(ask, "windows_provider", return_value=["agy"]), redirect_stderr(io.StringIO()) as err:
                args = ("agy", "gemini-pro", [{"content": "review"}], 5, lambda folder: (False, False))
                if ok:
                    self.assertEqual(ask.cli(*args, verify_model=True), result["response"])
                else:
                    with self.assertRaises(ValueError) as exc:
                        ask.cli(*args, verify_model=True)
                    self.assertNotIn("PRIVATE", str(exc.exception) + err.getvalue())
                self.assertIn("read_telemetry=" + expected, err.getvalue())

        run([read(0, 10), read(10, size - 10)], "verified_eof")
        running = read(0, size, state="STEP_STATE_RUNNING")
        run([running, read(0, size, state="STEP_STATE_COMPLETED")], "verified_eof")
        run([read(), read(10)], "unobserved")
        run([], "unobserved", status="ERROR", ok=False)
        run([], "unobserved", model="PRIVATE", ok=False)
        run([], "incomplete", status="TRUNCATED", ok=False)
        pending = read(10)
        del pending["step_update"]["tool_info"]["output"]
        for events in ([read(0, size - 1)], [read(0, 9), read(10, size - 10)], [read(10)],
                       [read(0, size + 1)], [read(0, True)], [read(), pending],
                       [running], [read(state="PENDING")], [read(state="IN_PROGRESS")],
                       [read(state="STEP_STATE_FAILED")], [read(error="PRIVATE")],
                       [read(tool_name="command")], [dict(event="step_update", step_update=dict(tool_name="command"))],
                       [read(), read(path="../PRIVATE/question.txt")], [dict(read(), truncated=True)],
                       [read(), dict(event="step_update", step_update=dict(state="CANCELED"))]):
            with self.subTest(events=events):
                run(events, "incomplete", ok=False)

    def test_agy_whole_plan_bounds_before_launch(self):
        def prepare(folder):
            with (folder / "change.diff").open("wb") as out:
                out.truncate(64 * 46080)
            return False, True

        with patch.object(ask.subprocess, "run") as client, patch.object(ask, "windows_provider", return_value=["agy"]):
            for model, stage in (("gemini-pro", prepare), ("g" * 33000, lambda folder: (False, False))):
                with self.assertRaisesRegex(ValueError, "narrow the inputs"):
                    ask.cli("agy", model, [{"content": "review"}], 5, stage, verify_model=True)
            client.assert_not_called()

    def test_claude_whole_plan_rejects_truncation(self):
        for metadata in ({"stop_reason": "max_tokens"}, {"truncated": True}, {"subtype": "error_max_turns"}):
            proc = subprocess.CompletedProcess([], 0, stdout=json.dumps(dict(result="OK", **metadata)))
            with patch.object(ask.subprocess, "run", return_value=proc), redirect_stderr(io.StringIO()), \
                    patch.object(ask, "windows_provider", return_value=["claude"]), self.assertRaises(ValueError):
                ask.cli("claude", "opus", [], 5, verify_model=True)

    def test_refuse_private_or_binary_files(self):
        (self.root / ".env").write_text("not-for-upload")
        (self.root / "folder").mkdir()
        (self.root / "folder" / "secret").write_text("not-for-upload")
        directory_link(self.root / "link", self.root / "folder")
        (self.root / "data.bin").write_bytes(b"abc\0")
        for path in [".env", "link/secret", "data.bin", "../test"]:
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

    def test_api_whole_plan_model_identity(self):
        cases = {
            "codex": ("gpt-6", "model", {"status": "completed", "output": [
                {"content": [{"type": "output_text", "text": "OK"}]}]}),
            "claude": ("opus", "model", {"content": [{"type": "text", "text": "OK"}]}),
            "agy": ("gemini-pro", "modelVersion", {"candidates": [
                {"finishReason": "STOP", "content": {"parts": [{"text": "OK"}]}}]}),
        }
        for provider, (model, key, body) in cases.items():
            with self.subTest(provider=provider), patch.dict(os.environ, self.env), \
                    patch("urllib.request.build_opener") as opener, redirect_stderr(io.StringIO()) as notice:
                def send(metadata):
                    response = json.dumps({**body, **metadata}).encode()
                    opener.return_value.open.return_value = io.BytesIO(response)
                    return ask.api(provider, model, [], 5, 120, verify_model=True)

                reported = {"claude": "claude-opus-5", "codex": "gpt-6-20270101", "agy": model}[provider]
                self.assertEqual(send({key: reported}), "OK")
                self.assertIn(f"reported={reported}", notice.getvalue())
                for bad in ({}, {key: model + "-mini"}, {key: "mismatch"}, {key: reported, "family": "other"}):
                    with self.assertRaises(ValueError):
                        send(bad)

    def test_pinned_claude_id_and_tier_aliases(self):
        for alias in ("haiku", "fable", "opusplan", "default"):
            with self.assertRaises(ValueError):
                ask.validate_route("claude", alias, "cli", None)
        with redirect_stderr(io.StringIO()):
            for suffix in ("", "-20270101", "-2027-01-01", "-v2.1", "-001"):
                ask.check_identity("claude", "claude-opus-4", "cli", {"model": "claude-opus-4" + suffix})
            for requested, reported in (("claude-opus-4", "claude-opus-4-7"),
                                        ("claude-opus-4-7", "claude-opus-4"),
                                        ("opus", "claude-opus-4-7[1m]")):
                with self.assertRaisesRegex(ValueError, "model conflict"):
                    ask.check_identity("claude", requested, "cli", {"modelUsage": {reported: {}}})

    def test_model_usage_conflicts_and_unverified_cli(self):
        for data in ({"modelUsage": {"claude-haiku-3": {}}}, {"modelUsage": []},
                     {"model": "claude-opus-4", "modelFamily": "gemini"},
                     {"model": "opus", "modelVersion": "claude-sonnet-5"}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ask.check_identity("claude", "opus", "cli", data)
        with redirect_stderr(io.StringIO()) as notice:
            ask.check_identity("agy", "gemini-pro", "cli", {})
        self.assertIn("reported=unverified", notice.getvalue())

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
        with ask.private_temp(self.root) as tmp:
            tmp.write("export GOOGLE_API_KEY='fixture'\n")
        Path(tmp.name).rename(key)
        with patch.dict(os.environ, {"AGENT_HARNESS_API_KEYS_FILE":str(key)}, clear=True):
            if os.name == "nt":
                # Add Everyone read permission independent of the OS language.
                subprocess.run(["icacls.exe", key, "/grant", "*S-1-1-0:R"], check=True,
                               stdout=subprocess.DEVNULL)
            else:
                key.chmod(0o644)
            with self.assertRaises(ValueError):
                ask.api_key("agy")
            if os.name == "nt":
                subprocess.run(["icacls.exe", key, "/remove:g", "*S-1-1-0"], check=True,
                               stdout=subprocess.DEVNULL)
            else:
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
        with ask.private_temp(self.root) as tmp:
            tmp.write("GOOGLE_API_KEY=alternate\nGEMINI_API_KEY=primary\n")
        Path(tmp.name).rename(key)
        with patch.dict(os.environ, {"AGENT_HARNESS_API_KEYS_FILE":str(key)}, clear=True):
            self.assertEqual(ask.api_key("agy"),"primary")

    def test_invalid_exclusion_settings_stop_file_selection(self):
        config = self.root / ".harness/settings.json"
        config.parent.mkdir()
        for value in ('{"secret_paths":["private"],"secret_paths":[]}', '[]', '{"review_exclude":[""]}'):
            config.write_text(value)
            with self.assertRaises(ValueError):
                ask.exclusions(self.root)

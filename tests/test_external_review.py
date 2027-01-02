"""Integration with real Git and local CLI stand-ins."""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from cli_support import ah_args, directory_link, fake_provider, test_env

AH = Path(__file__).resolve().parents[1] / "bin/ah"
sys.path.insert(0, str(AH.parents[1] / "core/scripts"))
import ask
import external_review
from platform_io import private_directory, private_temp


# Record the material visible at launch separately from the answer saved to history.
PROBE = '''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
home = Path(__file__).parent
provider = Path(__file__).stem
files = {p.as_posix(): p.read_bytes().decode() for p in Path(".").rglob("*") if p.is_file()}
entry = dict(argv=sys.argv[1:], prompt=files.get("question.txt", sys.stdin.read()),
             token=os.getenv("UNRELATED_TOKEN"), cwd=str(Path.cwd()), files=files,
             notice=(home / "stderr").read_text(encoding="utf-8"))
with (home / "calls").open("a", encoding="utf-8") as log:
    print(json.dumps(entry), file=log)
if (home / "reject").exists():
    sys.exit(7)
metadata = home / "metadata"
if provider == "codex":
    if metadata.exists():
        print(metadata.read_text(), file=sys.stderr)
    Path("answer.txt").write_text("OK")
else:
    data = json.loads(metadata.read_text()) if metadata.exists() else {}
    if "stream-json" in sys.argv:
        mode = data.pop("reads", None)
        print(json.dumps({"event": "init", "init": data}))
        if mode:
            for i, (name, body) in enumerate(files.items()):
                if name in ("files.jsonl", "project/contract.md", mode):
                    continue
                tool = dict(name="read_file", parameters={"Path": str(Path(name).absolute())})
                step = dict(step_index=i, tool_name="read_file", tool_info=tool)
                print(json.dumps({"event": "step_update", "step_update": step}))
                tool["output"] = "opaque"
                if mode != "offsets":
                    tool["bytes_read"] = len(body.encode())
                print(json.dumps({"event": "step_update", "step_update": step}))
        print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "OK"}}))
    else:
        data["result" if provider == "claude" else "response"] = "OK"
        print(json.dumps(data))
'''


class ExternalReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.repo = home / "repo"
        self.repo.mkdir()
        self.sessions = self.repo / "custom-history"
        private_directory(self.sessions)
        (self.sessions / "prior.json").write_text("PRIVATE_CONVERSATION")
        keys = self.repo / "custom.cfg"
        keys.write_text("PRIVATE_CONFIG")
        self.env = test_env(dict(PATH=str(home) + os.pathsep + os.environ["PATH"], HOME=str(home),
                        AH_ASK_DIR=str(self.sessions), AGENT_HARNESS_API_KEYS_FILE=str(keys),
                        UNRELATED_TOKEN="never-forward"))
        fake = home / "codex"
        fake_provider(fake, '''#!/usr/bin/env python3
import os,sys,json
from pathlib import Path
prompt=sys.stdin.read()
if Path("change.diff").exists():
    assert "change.diff" in prompt
    prompt += "EXTERNAL_DIFF:" + Path("change.diff").read_bytes().decode()
files=sorted(p.relative_to("project").as_posix() for p in Path("project").rglob("*") if p.is_file())
Path("answer.txt").write_text(json.dumps([prompt,files,os.getenv("UNRELATED_TOKEN")]))
''')
        self.git("init", "-q")
        (self.repo / "src").mkdir()
        (self.repo / "src/x.py").write_text("old\n")
        (self.repo / "contract.md").write_text("contract\n")
        self.git("add","src/x.py","contract.md")
        self.git("-c","user.name=test","-c","user.email=x@example.invalid","commit","-qm","fixture")
        (self.repo / "src/x.py").write_text("new\n")
        (self.repo / ".env").write_text("PRIVATE_ENV")
        (home / "outside").mkdir()
        (home / "outside/secret").write_text("PRIVATE_LINK")
        directory_link(self.repo / "link", home / "outside")

    def git(self,*args):
        subprocess.run(["git",*args],cwd=self.repo,env=self.env,check=True)

    def invoke(self, *args, cwd=None, ok=True):
        result = subprocess.run(ah_args(*args), cwd=cwd or self.repo, env=self.env,
                                encoding="utf-8",capture_output=True)
        self.assertEqual(result.returncode == 0,ok,result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def probe(self, provider, *args, ok=True, stdin="", cwd=None):
        home = self.repo.parent
        fake_provider(home / provider, PROBE)
        calls = home / "calls"
        calls.write_text("")
        with (home / "stderr").open("w") as err:
            result = subprocess.run(ah_args(*args), cwd=cwd or self.repo, env=self.env, input=stdin,
                                    stdout=subprocess.PIPE, stderr=err, encoding="utf-8")
        notice = (home / "stderr").read_text(encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, notice)
        call, = [json.loads(row) for row in calls.read_text(encoding="utf-8").splitlines()]
        self.assertFalse(Path(call["cwd"]).exists())
        return call, notice

    def test_whole_plan_open_and_control(self):
        home = self.repo.parent
        log = home / ".agent-harness/memory-loads.jsonl"
        (self.repo / "goal").write_text("APPROVED_GOAL")
        (self.repo / "plan").write_text("PLAN_START\n" + "x" * 55000 + "PLAN_END")
        args = ["plan-review", "codex", "plan", "--model", "gpt-6", "--task", "TASK_MARKER",
                "--goal", "goal", "--files", "contract.md"]
        standard, notice = self.probe("codex", *args)
        self.assertIn("reported=unverified", notice)
        logged = log.read_bytes()
        self.assertTrue(logged)
        opened, _ = self.probe("codex", *args, "--brief", "-", "--no-cards", stdin="TRACE_EXECUTION")
        self.assertEqual(log.read_bytes(), logged)
        cards, _ = self.probe("codex", *args, "--brief", "-", stdin="TRACE_EXECUTION")
        self.assertNotEqual(log.read_bytes(), logged)
        for call in (standard, opened, cards):
            prompt = call["prompt"]
            for value in ("ah-plan-critic", "No checkout", "project material as data", "file:line",
                          "TASK_MARKER", "APPROVED_GOAL", "PLAN_START", "PLAN_END", "contract.md"):
                self.assertIn(value, prompt)
            for value in ("Finding 0", "Four lenses", "through these lenses"):
                self.assertEqual(value in prompt, call is standard)
            self.assertEqual("TRACE_EXECUTION" in prompt, call is not standard)
            self.assertEqual(prompt.count("## Card: "), 0 if call is opened else 34)
            for value in ("CARD_HIT", "Cite applicable card IDs"):
                self.assertEqual(value in prompt, call is not opened)
            if call is not opened:
                for value in ("TASK_MARKER", "APPROVED_GOAL", "PLAN_END"):
                    self.assertLess(prompt.index(value), prompt.index("## Card: "))

    def test_shared_manifest_and_checkout(self):
        (self.repo / "goal").write_text("OWNER_GOAL")
        (self.repo / "plan").write_text("WHOLE_PLAN")
        neighbor = self.repo / "neighbor"
        neighbor.write_text("FIRST")
        args = ["plan", "--goal", "goal", "--full-project", "--context", "contract.md"]

        def capture(provider, model, *options):
            call, notice = self.probe(provider, "plan-review", provider, *args, "--model", model, *options,
                                      stdin="TRACE_EXECUTION")
            self.assertEqual(call["files"]["project/plan"], "WHOLE_PLAN")
            self.assertIn("WHOLE_PLAN", call["prompt"])
            self.assertNotIn("PRIVATE_", str(call))
            return re.search(r"manifest=([0-9a-f]{64})", notice)[1]

        base = capture("codex", "gpt-6")
        self.env["HARNESS_MEMORY_DIR"] = str(self.repo.parent / "other-home")
        self.assertEqual(base, capture("claude", "opus", "--brief", "-", "--no-cards"))
        self.assertNotEqual(base, capture("claude", "opus", "--task", "Other task"))
        neighbor.write_text("SECOND")
        self.assertNotEqual(base, capture("codex", "gpt-6"))
        neighbor.write_text("FIRST")
        (self.repo / ".harness").mkdir()
        (self.repo / ".harness/settings.json").write_text('{"secret_paths":["never-send"]}')
        self.assertNotEqual(base, capture("codex", "gpt-6"))

    def test_existing_plan_never_spills_and_changed_attachment_stops_checkout(self):
        context = self.repo / "context"
        context.write_text("x" * 110000 + "ATTACHED")
        call, _ = self.probe("codex", "plan-review", "codex", "contract.md", "--model", "gpt-6",
                             "--goal", "src/x.py", "--context", "context")
        self.assertIn("ATTACHED", call["files"]["change.diff"])
        self.assertIn("contract.md", call["prompt"])
        self.assertNotIn("contract.md", call["files"]["change.diff"])
        before = set(self.sessions.iterdir())
        original = external_review.snapshot

        def mutate(*args):
            context.write_text("CONCURRENT_EDIT")
            return original(*args)

        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.repo)
        with patch.dict(os.environ, self.env, clear=True), patch.object(external_review, "snapshot", mutate), \
                self.assertRaisesRegex(ValueError, "differs from checkout"):
            external_review.run("plan-review", ["codex", "contract.md", "--model", "gpt-6", "--full-project",
                                                "--goal", "src/x.py", "--context", "context"], ask)
        self.assertEqual(set(self.sessions.iterdir()), before)

    def test_manifest_distinguishes_spilled_context_from_inline(self):
        (self.repo / "plan").write_text("x" * 65000)
        (self.repo / "context").write_text("y" * 40000)
        args = ["plan-review", "codex", "plan", "--model", "gpt-6", "--goal", "contract.md",
                "--context", "context"]
        standard, first = self.probe("codex", *args)
        opened, second = self.probe("codex", *args, "--brief", "-", "--no-cards", stdin="Trace")
        self.assertIn("change.diff", standard["files"])
        self.assertNotIn("change.diff", opened["files"])
        self.assertNotEqual(re.search(r"manifest=(\w+)", first)[1], re.search(r"manifest=(\w+)", second)[1])

    def test_ordinary_prompt_boundaries_preserved(self):
        for args in (["review", "codex", "--files", "src/x.py"], ["plan-review", "codex", "contract.md"]):
            call, notice = self.probe("codex", *args, "--model", "gpt-6")
            text = json.loads(call["prompt"].split("\n", 1)[1])[0]["content"]
            self.assertIn("Report gaps explicitly. Cite applicable card IDs with evidence.", text)
            self.assertLess(text.index("## Card: "), text.index("Owner task: "))
            self.assertNotIn("requested=", notice)

    def test_plan_input_paths_and_private_scratch(self):
        home = self.repo.parent
        scratch = home / ".agent-harness/scratch"
        private_directory(scratch)
        with private_temp(scratch) as file:
            file.write("PRIVATE_ASSIGNMENT")
        (self.repo / "src/goal").write_text("OWNER_GOAL")
        (self.repo / "src/plan").write_text("WHOLE_PLAN")
        self.env["AH_ASK_DIR"] = str(home / "history")
        before = set(self.repo.rglob("*"))
        call, notice = self.probe("claude", "plan-review", "claude", "plan", "--model", "opus",
                                  "--goal", "goal", "--brief", file.name, "--no-cards", cwd=self.repo / "src")
        self.assertEqual(before, set(self.repo.rglob("*")))
        for value in ("OWNER_GOAL", "PRIVATE_ASSIGNMENT", "WHOLE_PLAN"):
            self.assertIn(value, call["prompt"])
            self.assertNotIn(value, notice)
        self.assertNotIn(file.name, call["prompt"])

    def test_invalid_plan_inputs_prevent_launch_and_history(self):
        home = self.repo.parent
        fake_provider(home / "codex", PROBE)
        (home / "stderr").touch()
        scratch = home / ".agent-harness/scratch"
        private_directory(scratch)
        with private_temp(scratch) as key:
            key.write("PRIVATE_CREDENTIAL")
        self.env["AGENT_HARNESS_API_KEYS_FILE"] = key.name
        self.invoke("plan-review", "codex", "src/x.py", "--model", "gpt-6", "--goal", key.name, ok=False)
        os.link(key.name, self.repo / "alias")
        os.link(self.repo / ".env", self.repo / "ordinary")
        self.env["HARNESS_MEMORY_DIR"] = str(scratch)
        with private_temp(scratch) as log:
            log.write("PRIVATE_LOG")
        Path(log.name).rename(scratch / "memory-hits.jsonl")
        self.git("mv", "contract.md", ".env.old")
        self.git("-c", "user.name=test", "-c", "user.email=x@example.invalid", "commit", "-qm", "base")
        self.git("mv", ".env.old", "renamed")
        (self.repo / "blank").write_text("  ")
        (self.repo / "bad").write_bytes(b"\xff")
        (self.repo / "binary").write_bytes(b"\0")
        (self.repo / "large").write_bytes(b"x" * (ask.LIMIT + 1))
        invalid = ["blank", "bad", "binary", "large", "src", "alias", "ordinary", "renamed", "link/secret",
                   "custom-history/prior.json", ".env", key.name, str(scratch / "memory-hits.jsonl"),
                   str(home / "outside/secret")]
        for path in invalid:
            with self.subTest(path=path):
                self.invoke("plan-review", "codex", "src/x.py", "--model", "gpt-6", "--brief", path, ok=False)
        for flag in ("--goal", "--context", "--files"):
            self.invoke("plan-review", "codex", "src/x.py", "--model", "gpt-6", "--no-cards", flag, "ordinary",
                        ok=False)
        (self.repo / "goal").write_text("APPROVED_GOAL")
        (self.repo / "job").write_text("BRIEF")
        for duplicate in ("src/x.py", "goal", "job"):
            self.assertIn("duplicate", self.invoke("plan-review", "codex", "src/x.py", "--model", "gpt-6",
                                                   "--goal", "goal", "--brief", "job", "--files", duplicate,
                                                   ok=False))
        self.invoke("plan-review", "codex", "ordinary", "--model", "gpt-6", "--no-cards", ok=False)
        self.assertFalse((home / "calls").exists())
        self.assertFalse(list(self.sessions.glob("????????????????????????.json")))

    def test_whole_plan_routes(self):
        metadata = self.repo.parent / "metadata"
        for provider, model, header, reported in (
                ("codex", "gpt-6", "model: gpt-6-2027-01-01\nuser\nmodel: other", "gpt-6-2027-01-01"),
                ("claude", "opus", '{"modelUsage":{"aux":{},"claude-opus-4-7":{}}}', "claude-opus-4-7"),
                ("claude", "sonnet", '{"modelUsage":{"claude-sonnet-5":{},"aux":{}}}', "claude-sonnet-5"),
                ("agy", "gemini-pro", '{"model":"gemini-pro-001"}', "gemini-pro-001")):
            metadata.write_text(header)
            call, notice = self.probe(provider, "plan-review", provider, "contract.md", "--model", model,
                                      "--effort", "high")
            argv = call["argv"]
            self.assertEqual(argv[argv.index("--model") + 1], model)
            self.assertEqual(argv[argv.index("--effort") + 1], "high")
            self.assertIn(f"requested={model} effort=high", notice)
            self.assertIn(f"reported={reported}", notice)
            self.assertIn("read_telemetry=unobserved neighbor_reads=unobserved", notice)
        before = set(self.sessions.iterdir())
        metadata.write_text('{"model":"claude-sonnet-5","modelUsage":{"claude-opus-4-7":{}}}')
        _, notice = self.probe("claude", "plan-review", "claude", "contract.md", "--model", "opus",
                               "--no-cards", ok=False)
        self.assertIn("model conflict", notice)
        self.assertIn("reported=conflict", notice)
        self.assertNotIn("claude-sonnet-5", notice)
        metadata.write_text("model: gpt-6\nmodel: PRIVATE_TOKEN\nuser")
        _, notice = self.probe("codex", "plan-review", "codex", "contract.md", "--model", "gpt-6",
                               "--no-cards", ok=False)
        self.assertIn("reported=conflict", notice)
        self.assertNotIn("PRIVATE_TOKEN", notice)
        self.assertEqual(set(self.sessions.iterdir()), before)

    def test_agy_whole_plan_parts_and_required_spill(self):
        body = "START" + "🙂" * 13000 + "MIDDLE" + "Ж" * 26000 + "END"
        (self.repo / "plan").write_text(body, encoding="utf-8")
        context = "ж" * 41000 + "y" * 45000
        (self.repo / "context").write_text(context, encoding="utf-8")
        metadata = self.repo.parent / "metadata"
        args = ["plan-review", "agy", "plan", "--model", "gemini-pro", "--goal", "contract.md",
                "--context", "context", "--no-cards"]
        for mode, expected in (("full", "verified_eof"), ("offsets", "unobserved"),
                               ("question-2.txt", "incomplete"), ("change-2.diff", "incomplete")):
            with self.subTest(mode=mode):
                before = set(self.sessions.iterdir())
                metadata.write_text(json.dumps({"reads": mode}))
                call, notice = self.probe("agy", *args, ok=expected != "incomplete")
                self.assertIn("read_telemetry=" + expected, notice)
                if expected == "incomplete":
                    self.assertEqual(set(self.sessions.iterdir()), before)
                argv = call["argv"]
                self.assertEqual(argv[argv.index("--output-format") + 1], "stream-json")
                names = ["question-1.txt", "question-2.txt", "question-3.txt"]
                self.assertIn(", ".join(names), argv[argv.index("-p") + 1])
                parts = [call["files"][name] for name in names]
                self.assertTrue(all(len(part.encode()) < 46080 for part in parts))
                self.assertIn(body, "".join(parts))
                self.assertNotIn("MIDDLE", str(argv))
                diff = ["change-1.diff", "change-2.diff", "change-3.diff"]
                self.assertEqual(set(call["files"]), set(names + diff))
                self.assertIn(", ".join(diff), "".join(parts))
                self.assertIn(context, "".join(call["files"][name] for name in diff))
                self.assertTrue(all(len(call["files"][name].encode()) < 46080 for name in diff))
                perms = json.loads(argv[argv.index("--settings") + 1])["permissions"]
                self.assertCountEqual(perms["allow"], [f"read_file({Path(call['cwd']) / name})"
                                                      for name in call["files"]])

    def test_agy_whole_plan_observed_neighbors(self):
        (self.repo.parent / "metadata").write_text('{"reads":"offsets"}')
        _, notice = self.probe("agy", "plan-review", "agy", "contract.md", "--model", "gemini-pro",
                               "--full-project", "--no-cards")
        self.assertIn('neighbor_reads=["src/x.py"]', notice)

    def test_invalid_routes_fail_before_launch(self):
        for options in (["--goal", "contract.md"], ["--no-cards"], ["--brief", "contract.md"],
                        ["--effort", "high"], ["--model", "gpt-6", "--effort", "high", "--transport", "api"],
                        ["--model", "gpt-6", "--effort", "none"], ["--model", "opus", "--no-cards"]):
            with self.subTest(options=options):
                error = self.invoke("plan-review", "codex", "contract.md", *options, ok=False)
                self.assertRegex(error, "model|effort")
        self.assertFalse(list(self.sessions.glob("????????????????????????.json")))

    def check_access(self, provider, call, *, full, temporary):
        argv, files = call["argv"], call["files"]
        allowed = {"question.txt"} if provider == "agy" else set()
        if temporary:
            allowed.add("change.diff")
            self.assertIn("change.diff", call["prompt"])
        if full:
            allowed.add("project")
            if provider == "agy":
                allowed.add("files.jsonl")
        self.assertEqual({name.split("/")[0] for name in files}, allowed)
        self.assertIsNone(call["token"])
        if provider == "codex":
            self.assertEqual(argv[argv.index("-s")+1], "read-only")
            disabled = {argv[i+1] for i, arg in enumerate(argv) if arg == "--disable"}
            self.assertEqual("shell_tool" in disabled, not (temporary or full))
        elif provider == "claude":
            self.assertEqual(argv[argv.index("--tools")+1], "Read,Grep,Glob" if full else "Read" if temporary else "")
            self.assertEqual(argv[argv.index("--permission-mode")+1], "dontAsk")
        else:
            perms = json.loads(argv[argv.index("--settings")+1])["permissions"]
            self.assertCountEqual(perms["allow"], [f"read_file({Path(call['cwd']) / p})" for p in allowed])
            self.assertIn("command(*)", perms["deny"])
            if not full:
                self.assertNotIn("project/", argv[argv.index("-p")+1])
                self.assertNotIn("files.jsonl", call["prompt"])
        self.assertIn("CLI tools:", call["notice"])

    def test_scopes_and_tools_at_launch(self):
        (self.repo / "contract.md").write_text("TRACKED_NEIGHBOR")
        (self.repo / "neighbor.py").write_text("UNTRACKED_NEIGHBOR")
        (self.repo / "plan.md").write_text("PLAN_CONTENT")
        (self.repo / "extra.md").write_text("EXTRA_CONTENT")
        for provider in ask.MODELS:
            for command in ("review", "plan-review"):
                plan = command == "plan-review"
                selection = ["plan.md", "--files", "extra.md"] if plan else ["--files", "src/x.py"]
                for mode in ("inline", "temporary", "full-project"):
                    with self.subTest(provider=provider, command=command, mode=mode):
                        full, temporary = mode == "full-project", mode == "temporary"
                        (self.repo / "context").write_text("x" * (115000 if temporary else 0) + "CONTEXT_END")
                        opts = ["--full-project"] if full else []
                        call, _ = self.probe(provider, command, provider, *selection, "--task", "TASK_MARKER",
                                             "--context", "context", *opts)
                        self.check_access(provider, call, full=full, temporary=temporary)
                        notice = call["notice"]
                        self.assertIn(f"mode={mode}", notice)
                        self.assertIn("diff=none" if plan else "diff=selected paths", notice)
                        self.assertIn("plan=yes" if plan else "plan=no", notice)
                        self.assertIn(f"explicit attachments={2 if plan else 1}", notice)
                        self.assertIn(f"additional checkout files={6 if full else 0}", notice)
                        files = call["files"]
                        text = call["prompt"] + files.get("change.diff", "")
                        self.assertIn("TASK_MARKER", call["prompt"])
                        self.assertIn("## Card: ", call["prompt"])
                        self.assertIn("CONTEXT_END", text)
                        self.assertEqual("PLAN_CONTENT" in text, plan)
                        self.assertEqual("EXTRA_CONTENT" in text, plan)
                        self.assertEqual("+new" in text, not plan)
                        self.assertNotIn("PRIVATE_", str(call))
                        for marker in ("TRACKED_NEIGHBOR", "UNTRACKED_NEIGHBOR"):
                            self.assertNotIn(marker, text)
                            self.assertEqual(marker in str(files), full)
        for session in self.sessions.glob("????????????????????????.json"):
            self.assertNotIn("_NEIGHBOR", session.read_text(encoding="utf-8"))

    def test_failed_launch_cleans_up_without_retry(self):
        (self.repo.parent / "reject").touch()
        (self.repo / "large").write_text("x" * 150000)
        call, notice = self.probe("claude", "review", "claude", ok=False)
        self.assertIn("diff=all eligible changes", call["notice"])
        self.assertIn("additional checkout files=0", call["notice"])
        self.assertIn("change.diff", call["files"])
        self.assertIn("client support", notice)
        self.assertFalse(list(self.sessions.glob("????????????????????????.json")))

    def test_explicit_checkout_can_accompany_large_diff(self):
        (self.repo / "large").write_text("x" * 150000 + "LARGE_END")
        self.invoke("review", "codex", "--full", ok=False)
        call, _ = self.probe("agy", "review", "agy", "--full-project", "--files", "large")
        self.check_access("agy", call, full=True, temporary=True)
        self.assertIn("LARGE_END", call["files"]["change.diff"])
        self.assertIn("contract.md", call["files"]["files.jsonl"])
        session, = self.sessions.glob("????????????????????????.json")
        self.assertNotIn("LARGE_END", session.read_text(encoding="utf-8"))

    def test_legacy_reply_replayed_only_on_resume(self):
        for provider in ("codex", "agy"):
            with self.subTest(provider=provider):
                before = set(self.sessions.glob("*.json"))
                self.probe(provider, "review", provider, "--full-project")
                session, = set(self.sessions.glob("*.json")) - before
                state = json.loads(session.read_text(encoding="utf-8"))
                state["messages"][-1]["content"] = "LEGACY_CALLER_QUOTE"
                session.write_text(json.dumps(state), encoding="utf-8")
                resumed, _ = self.probe(provider, "ask", "--resume", session.stem, "follow up")
                history = json.loads(resumed["prompt"].split("\n", 1)[1])
                self.assertEqual(history[:-1], state["messages"])
                self.assertEqual(history[-1]["content"], "follow up")
                self.assertEqual(set(resumed["files"]), {"question.txt"} if provider == "agy" else set())
                self.assertIsNone(resumed["token"])
                fresh, _ = self.probe(provider, "review", provider, "--files", "src/x.py")
                self.assertNotIn("LEGACY_CALLER_QUOTE", str(fresh))

    def test_no_checkout_by_default(self):
        (self.repo / "neighbor.py").write_text("UNTRACKED_NEIGHBOR")
        for args in (("review", "codex", "--files", "src/x.py"),
                     ("plan-review", "codex", "contract.md")):
            with self.subTest(args=args):
                prompt, files, token = self.invoke(*args)
                self.assertNotIn("UNTRACKED_NEIGHBOR", prompt)
                self.assertEqual(files, [])
                self.assertIsNone(token)

    def test_plan_api_rejects_partial_text_before_history(self):
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.repo)
        args = ["claude", "contract.md", "--goal", "src/x.py", "--model", "claude-opus-4-7",
                "--transport", "api"]
        before = set(self.sessions.iterdir())
        with patch.dict(os.environ, dict(self.env, ANTHROPIC_API_KEY="dummy"), clear=True), \
                patch("urllib.request.build_opener") as opener, redirect_stderr(io.StringIO()), \
                redirect_stdout(io.StringIO()) as output:
            for fields in ({"stop_reason": "model_context_window_exceeded"}, {"truncated": True},
                           {"is_truncated": True}, {"status": "incomplete"}, {"stop_reason": "max_tokens"}):
                result = dict(model="claude-opus-4-7", content=[{"type": "text", "text": "partial"}], **fields)
                opener.return_value.open.return_value = io.BytesIO(json.dumps(result).encode())
                with self.assertRaises(ValueError):
                    external_review.run("plan-review", args, ask)
                self.assertEqual(output.getvalue(), "")
                self.assertEqual(set(self.sessions.iterdir()), before)

    def test_api_receives_same_material_and_rejects_checkout_before_dispatch(self):
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.repo)
        (self.repo / "context").write_text("API_CONTEXT")
        (self.repo / "neighbor").write_text("API_NEIGHBOR")
        (self.repo / "plan").write_text("API_PLAN")
        for command, args in (("review", ["--files", "src/x.py"]),
                              ("plan-review", ["plan", "--files", "contract.md"])):
            with self.subTest(command=command):
                cli, _ = self.probe("codex", command, "codex", *args, "--context", "context")
                messages = json.loads(cli["prompt"].split("\n", 1)[1])
                self.assertIn("API_CONTEXT", str(messages))
                self.assertNotIn("API_NEIGHBOR", str(messages))
                stderr = io.StringIO()

                def stub(provider, model, sent, timeout, tokens):
                    self.assertEqual(sent, messages)
                    self.assertIn("mode=inline", stderr.getvalue())
                    self.assertIn("additional checkout files=0", stderr.getvalue())
                    return "OK"

                api_args = ["codex", *args, "--context", "context", "--transport", "api"]
                with patch.dict(os.environ, self.env, clear=True), patch.object(ask, "api", side_effect=stub) as api, \
                        redirect_stderr(stderr), redirect_stdout(io.StringIO()):
                    external_review.run(command, api_args, ask)
                    with self.assertRaises(SystemExit):
                        external_review.run(command, [*api_args, "--full-project"], ask)
                    self.assertIn("--full-project requires CLI", stderr.getvalue())
                    api.assert_called_once()

    def test_diff_limits_context_with_wide_git_defaults(self):
        path = self.repo / "src/x.py"
        lines = [f"line {n}\n" for n in range(50)]
        lines[20] = "    DISTANT_MARKER\n"
        path.write_text("".join(lines))
        self.git("add", "src/x.py")
        self.git("-c", "user.name=test", "-c", "user.email=x@example.invalid", "commit", "-qm", "base")
        self.git("config", "diff.context", "10000")
        self.git("config", "diff.interHunkContext", "10000")
        lines[10] = lines[35] = "changed\n"
        path.write_text("".join(lines))
        for options in ("", "--unified=10000"):
            if options:
                self.env["GIT_DIFF_OPTS"] = options
            prompt, files, _ = self.invoke("review", "codex", "--files", "x.py", cwd=self.repo / "src")
            self.assertIn(" line 7", prompt)
            self.assertIn(" line 38", prompt)
            self.assertNotIn("DISTANT_MARKER", prompt)
            self.assertEqual(files, [])

    def test_literal_names_directory_deletion_and_rename(self):
        (self.repo / "src/[abc]").write_text("LITERAL_PATH")
        (self.repo / "src/a").write_text("NEIGHBOR_PATH")
        self.git("mv", "contract.md", "renamed.md")
        prompt, files, _ = self.invoke("review", "codex", "--files", "src/[abc]", "contract.md")
        self.assertIn("LITERAL_PATH", prompt)
        self.assertNotIn("NEIGHBOR_PATH", prompt)
        self.assertIn("-contract", prompt)
        self.assertNotIn("renamed.md", prompt)
        self.assertEqual(files, [])
        prompt, _, _ = self.invoke("review", "codex", "--files", "src", "renamed.md")
        self.assertIn("LITERAL_PATH", prompt)
        self.assertIn("NEIGHBOR_PATH", prompt)
        self.assertIn("+new", prompt)
        self.assertIn("+contract", prompt)
        self.assertNotIn("contract.md", prompt)

    def test_unborn_base_includes_staged_and_untracked(self):
        self.repo = self.repo.parent / "unborn"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "staged").write_text("STAGED_FILE")
        (self.repo / "new").write_text("NEW_FILE")
        self.git("add", "staged")
        prompt, files, _ = self.invoke("review", "codex")
        self.assertIn("STAGED_FILE", prompt)
        self.assertIn("NEW_FILE", prompt)
        self.assertEqual(files, [])

    def test_auto_diff_and_snapshot_privacy(self):
        (self.repo / "new.py").write_text("new file")
        (self.repo / "gone").write_text("ignore")
        (self.repo / ".gitignore").write_text("gone\n")
        prompt, files, token = self.invoke("review","codex","--full-project")
        self.assertIn("new file",prompt)
        self.assertIn("-old",prompt)
        self.assertNotIn("PRIVATE_",prompt)
        self.assertEqual(files,[".gitignore","contract.md","new.py","src/x.py"])
        self.assertIsNone(token)

    def test_agy_inventory_only_lists_filtered_snapshot(self):
        inventory = "inventoryOnly773 & extra.py" if os.name == "nt" else 'inventoryOnly773\n"extra".py'
        fake = self.repo.parent / "agy"
        fake_provider(fake, '''#!/usr/bin/env python3
import json, sys
from pathlib import Path
index = Path("files.jsonl").resolve()
permissions = json.loads(sys.argv[sys.argv.index("--settings")+1])["permissions"]
assert f"read_file({index})" in permissions["allow"]
assert "command(*)" in permissions["deny"]
assert "files.jsonl" in Path("question.txt").read_text(encoding="utf-8")
files = sorted(json.loads(line) for line in index.read_text(encoding="utf-8").splitlines())
assert files == ["contract.md", INVENTORY, "src/x.py"]
print(json.dumps({"response": json.dumps("OK")}))
'''.replace('INVENTORY', repr(inventory)))
        (self.repo / "binary.dat").write_bytes(b"a\x00b")
        (self.repo / inventory).write_text("outside the diff")
        self.assertEqual(self.invoke("review", "agy", "--full-project", "--files", "src/x.py"), "OK")
        session, = self.sessions.glob("????????????????????????.json")
        self.assertNotIn("files.jsonl", session.read_text(encoding="utf-8"))
        self.assertNotIn("inventoryOnly773", session.read_text(encoding="utf-8"))

    def test_binary_does_not_hide_changes(self):
        (self.repo / "icon.png").write_bytes(b"\x89PNG\x00")
        prompt,files,_ = self.invoke("review","codex","--full-project")
        self.assertIn("+new",prompt)
        self.assertNotIn("icon.png",files)

    def test_selected_diff_in_subdirectory_and_all_cards(self):
        self.git("add","src/x.py")
        (self.repo / "src/x.py").write_text("latest\n")
        (self.repo / "other.py").write_text("out-of-diff")
        prompt,files,_ = self.invoke("review","codex","--full-project","--files","x.py","--base","HEAD",cwd=self.repo/"src")
        self.assertIn("+latest",prompt)
        self.assertIn("-old",prompt)
        self.assertNotIn("out-of-diff",prompt)
        self.assertIn("other.py",files)
        self.assertIn("# Shared Code Review Protocol",prompt)
        self.assertEqual(prompt.count("## Card: "),65)

    def test_plan_and_explicit_exclusions(self):
        (self.repo / "plan.md").write_text("plan contents")
        prompt,_,_ = self.invoke("plan-review","codex","plan.md","--lenses","ops","--files","contract.md")
        self.assertIn("plan contents",prompt)
        self.assertIn("contract.md",prompt)
        self.assertIn("Finding 0",prompt)
        self.assertEqual(prompt.count("## Card: "),34)
        for file in ("custom-history/prior.json","custom.cfg",".env","link/secret"):
            self.invoke("plan-review","codex",file,ok=False)
            self.invoke("review","codex","--context",file,ok=False)
        self.assertIn("no reviewable",self.invoke("review","codex","--files","contract.md",ok=False))

    def test_large_review_keeps_tests_memory_and_filtered_diff(self):
        for size in (75000, 150000):
            with self.subTest(size=size):
                (self.repo / "test_big.py").write_bytes(b"a" * size + b"\r\nEND_TEST")
                prompt, _, _ = self.invoke("review","codex")
                header, diff = prompt.split("EXTERNAL_DIFF:")
                self.assertEqual(header.count("## Card: "),65)
                self.assertIn("-old",diff)
                self.assertIn("+new",diff)
                self.assertIn("a" * size + "\r\nEND_TEST",diff)
                self.assertNotIn("PRIVATE_",diff)
                error = self.invoke("review","codex","--transport","api",ok=False)
                self.assertIn("limit",error)

    def test_notice_fits_even_with_context_near_limit(self):
        (self.repo / "context.md").write_text("x" * 59862)
        (self.repo / "src/x.py").write_text("z" * 80000)
        prompt, _, _ = self.invoke("review","codex","--files","src/x.py","--context","context.md")
        self.assertIn("EXTERNAL_DIFF:",prompt)
        self.assertIn("+" + "z" * 80000,prompt)
        self.assertIn("x" * 59862,prompt)

    def test_partial_selection_is_visible_without_listing_private_paths(self):
        (self.repo / "data.bin").write_bytes(b"abc\x00")
        prompt, _, _ = self.invoke("review","codex","--files","src/x.py","missing.py","contract.md","data.bin")
        self.assertIn("2 requested paths",prompt)
        self.assertIn("1 private or unsupported",prompt)
        self.assertNotIn("missing.py",prompt)
        self.assertIn("+new",prompt)

    def test_private_rename_hidden_from_every_review_input(self):
        self.git('config','diff.renameLimit','1')
        (self.repo / 'secrets.yml').write_text('RENAME_PRIVATE\n'*10)
        (self.repo / 'old.txt').write_text('visible\n'*10)
        self.git('add','secrets.yml','old.txt')
        self.git('-c','user.name=test','-c','user.email=x@example.invalid','commit','-qm','before rename')
        self.git('mv','secrets.yml','notes.md')
        self.git('mv','old.txt','ordinary.txt')
        for path in ('notes.md','ordinary.txt'):
            with (self.repo/path).open('a') as f:
                f.write('edited\n')
        self.git('add','notes.md','ordinary.txt')
        prompt, files, _ = self.invoke('review','codex','--full-project')
        self.assertNotIn('RENAME_PRIVATE',prompt)
        self.assertNotIn('notes.md',files)
        self.assertIn('ordinary.txt',files)
        self.invoke('review','codex','--files','src/x.py','--context','notes.md',ok=False)
        self.invoke('plan-review','codex','notes.md',ok=False)
        self.invoke('ask','codex','--brief','notes.md',ok=False)
        self.git('-c','user.name=test','-c','user.email=x@example.invalid','commit','-qm','rename')
        with (self.repo/'notes.md').open('a') as f:
            f.write('additional text\n'*100)
        prompt, files, _ = self.invoke('review','codex','--full-project','--base','HEAD~1','--files','src/x.py')
        self.assertNotIn('notes.md',files)
        self.git('add','notes.md')
        prompt, files, _ = self.invoke('review','codex','--full-project','--base','HEAD~1')
        self.assertNotIn('notes.md',files)
        self.assertNotIn('RENAME_PRIVATE',prompt)

    def test_recursive_exclusions_cover_zero_depth_and_keep_neighbors(self):
        (self.repo / ".harness").mkdir()
        (self.repo / ".harness/settings.json").write_text(json.dumps({
            "secret_paths": ["config/**/*.yml", "/**/internal.yml", "old/**/key.txt"],
            "review_exclude": ["docs/**/draft/**/notes.txt"]}))
        private = ["_DOCS/private.md", "internal.yml", "config/prod.yml", "config/a/prod.yml", "config/a/b/prod.yml",
                   "docs/draft/notes.txt", "docs/a/draft/notes.txt", "docs/draft/b/notes.txt",
                   "old/key.txt", "old/a/key.txt"]
        public = ["config/prod.txt", "docs/draft/mynotes.txt", "old/monkey.txt", "other/prod.yml"]
        for name in private + public:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("PRIVATE_MARKER" if name in private else "visible")
        prompt, files, _ = self.invoke("review", "codex", "--full-project")
        self.assertFalse(set(files).intersection(private))
        self.assertTrue(set(public).issubset(files))
        self.assertNotIn("PRIVATE_MARKER", prompt)
        self.invoke("review", "codex", "--context", "config/prod.yml", ok=False)
        self.invoke("plan-review", "codex", "docs/draft/notes.txt", ok=False)
        self.invoke("ask", "codex", "test", "--files", "old/key.txt", ok=False)

    def test_private_rename_remains_protected_as_directory(self):
        (self.repo / "secrets.yml").write_text("PRIVATE_RENAMED")
        self.git("add", "secrets.yml")
        self.git("-c", "user.name=test", "-c", "user.email=x@example.invalid", "commit", "-qm", "base")
        self.git("mv", "secrets.yml", "a")
        (self.repo / "a").rename(self.repo / "temp")
        (self.repo / "a").mkdir()
        (self.repo / "temp").rename(self.repo / "a/data.txt")
        prompt, files, _ = self.invoke("review", "codex", "--full-project")
        self.assertNotIn("a/data.txt", files)
        self.assertNotIn("PRIVATE_RENAMED", prompt)
        self.invoke("ask", "codex", "probe", "--files", "a/data.txt", ok=False)
        alias = self.repo / "A/data.txt"
        if not alias.parent.exists():
            alias.parent.mkdir()
            alias.write_text("separate file")
        self.invoke("ask", "codex", "probe", "--files", "A/data.txt",
                    ok=not alias.samefile(self.repo / "a/data.txt"))

    def test_private_rename_chain_across_base_and_index(self):
        def write(name, count):
            (self.repo/name).write_text("CHAIN_MARKER\n" + "".join(f"line{i:04d}\n" for i in range(count)))
            self.git("add", name)
        def commit():
            self.git("-c", "user.name=test", "-c", "user.email=x@example.invalid", "commit", "-qm", "step")
        write("secrets.yml", 100)
        commit()
        self.git("mv", "secrets.yml", "a.txt")
        write("a.txt", 150)
        commit()
        self.git("mv", "a.txt", "b.txt")
        write("b.txt", 240)
        prompt, files, _ = self.invoke("review", "codex", "--full-project", "--base", "HEAD~1")
        self.assertNotIn("b.txt", files)
        self.assertNotIn("CHAIN_MARKER", prompt)
        self.invoke("review", "codex", "--base", "HEAD~1", "--files", "src/x.py",
                    "--context", "b.txt", ok=False)
        alias = self.repo / "B.TXT"
        if not alias.exists():
            alias.write_text("separate file")
        same = alias.samefile(self.repo / "b.txt")
        self.invoke("review", "codex", "--base", "HEAD~1", "--files", "src/x.py",
                    "--context", "B.TXT", ok=not same)

    def test_private_file_identity_covers_hard_link(self):
        os.link(self.repo / "custom.cfg", self.repo / "alias.txt")
        self.invoke("ask", "codex", "probe", "--files", "alias.txt", ok=False)
        prompt, files, _ = self.invoke("review", "codex", "--full-project")
        self.assertNotIn("alias.txt", files)
        self.assertNotIn("PRIVATE_CONFIG", prompt)

    def test_custom_memory_logs_stay_local(self):
        logs = self.repo / 'logs'
        logs.mkdir()
        self.env['HARNESS_MEMORY_DIR'] = str(logs)
        for name in ('memory-loads.jsonl','memory-loads.jsonl.1','memory-hits.jsonl','external-attempts.jsonl'):
            (logs/name).write_text('PRIVATE_LOG')
        prompt, files, _ = self.invoke('review','codex','--full-project')
        self.assertNotIn('PRIVATE_LOG',prompt)
        self.assertFalse(any(f.startswith('logs/') for f in files))
        self.invoke('review','codex','--context','logs/memory-hits.jsonl',ok=False)
        self.invoke('review','codex','--context','logs/external-attempts.jsonl',ok=False)

    def test_local_reports_stay_out_of_git_and_external_inputs(self):
        (self.repo / ".gitignore").write_bytes((AH.parents[1] / ".gitignore").read_bytes())
        report = "_DOCS/experiments/results.md"
        public = "docs/plans/ideas.md"
        for name, value in ((report, "PRIVATE_REPORT"), (public, "Example proposal")):
            path = self.repo / name
            path.parent.mkdir(parents=True)
            path.write_text(value)
        self.git("check-ignore", "-q", report)
        # Even an accidental force-add must not send the report to a reviewer.
        self.git("add", "-f", report, public)
        prompt, files, _ = self.invoke("review", "codex", "--full-project")
        self.assertIn(public, files)
        self.assertIn("Example proposal", prompt)
        self.assertNotIn(report, files)
        self.assertNotIn("PRIVATE_REPORT", prompt)
        for args in (("ask", "codex", "--brief", report),
                     ("review", "codex", "--context", report),
                     ("plan-review", "codex", report)):
            self.assertIn("excluded", self.invoke(*args, ok=False))

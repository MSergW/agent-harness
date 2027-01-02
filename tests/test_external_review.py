"""Integration with real Git and local CLI stand-ins."""
import io
import json
import os
from pathlib import Path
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
from platform_io import private_directory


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
if provider == "codex":
    Path("answer.txt").write_text("OK")
else:
    print(json.dumps({"result" if provider == "claude" else "response": "OK"}))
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

    def probe(self, provider, *args, ok=True):
        home = self.repo.parent
        fake_provider(home / provider, PROBE)
        calls = home / "calls"
        calls.write_text("")
        with (home / "stderr").open("w") as err:
            result = subprocess.run(ah_args(*args), cwd=self.repo, env=self.env,
                                    stdout=subprocess.PIPE, stderr=err, encoding="utf-8")
        notice = (home / "stderr").read_text(encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, notice)
        call, = [json.loads(row) for row in calls.read_text(encoding="utf-8").splitlines()]
        self.assertFalse(Path(call["cwd"]).exists())
        return call, notice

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

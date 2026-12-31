"""Integration with real Git and local CLI stand-ins."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from cli_support import ah_args, directory_link, fake_provider, test_env

AH = Path(__file__).resolve().parents[1] / "bin/ah"
sys.path.insert(0, str(AH.parents[1] / "core/scripts"))
from platform_io import private_directory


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

    def test_auto_diff_and_snapshot_privacy(self):
        (self.repo / "new.py").write_text("new file")
        (self.repo / "gone").write_text("ignore")
        (self.repo / ".gitignore").write_text("gone\n")
        prompt, files, token = self.invoke("review","codex")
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
        self.assertEqual(self.invoke("review", "agy", "--files", "src/x.py"), "OK")
        session, = self.sessions.glob("????????????????????????.json")
        self.assertNotIn("files.jsonl", session.read_text(encoding="utf-8"))
        self.assertNotIn("inventoryOnly773", session.read_text(encoding="utf-8"))

    def test_binary_does_not_hide_changes(self):
        (self.repo / "icon.png").write_bytes(b"\x89PNG\x00")
        prompt,files,_ = self.invoke("review","codex")
        self.assertIn("+new",prompt)
        self.assertNotIn("icon.png",files)

    def test_selected_diff_in_subdirectory_and_all_cards(self):
        self.git("add","src/x.py")
        (self.repo / "src/x.py").write_text("latest\n")
        (self.repo / "other.py").write_text("out-of-diff")
        prompt,files,_ = self.invoke("review","codex","--files","x.py","--base","HEAD",cwd=self.repo/"src")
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
        prompt, files, _ = self.invoke('review','codex')
        self.assertNotIn('RENAME_PRIVATE',prompt)
        self.assertNotIn('notes.md',files)
        self.assertIn('ordinary.txt',files)
        self.invoke('review','codex','--files','src/x.py','--context','notes.md',ok=False)
        self.invoke('plan-review','codex','notes.md',ok=False)
        self.invoke('ask','codex','--brief','notes.md',ok=False)
        self.git('-c','user.name=test','-c','user.email=x@example.invalid','commit','-qm','rename')
        with (self.repo/'notes.md').open('a') as f:
            f.write('additional text\n'*100)
        prompt, files, _ = self.invoke('review','codex','--base','HEAD~1','--files','src/x.py')
        self.assertNotIn('notes.md',files)
        self.git('add','notes.md')
        prompt, files, _ = self.invoke('review','codex','--base','HEAD~1')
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
        prompt, files, _ = self.invoke("review", "codex")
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
        prompt, files, _ = self.invoke("review", "codex")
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
        prompt, files, _ = self.invoke("review", "codex", "--base", "HEAD~1")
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
        prompt, files, _ = self.invoke("review", "codex")
        self.assertNotIn("alias.txt", files)
        self.assertNotIn("PRIVATE_CONFIG", prompt)

    def test_custom_memory_logs_stay_local(self):
        logs = self.repo / 'logs'
        logs.mkdir()
        self.env['HARNESS_MEMORY_DIR'] = str(logs)
        for name in ('memory-loads.jsonl','memory-loads.jsonl.1','memory-hits.jsonl'):
            (logs/name).write_text('PRIVATE_LOG')
        prompt, files, _ = self.invoke('review','codex')
        self.assertNotIn('PRIVATE_LOG',prompt)
        self.assertFalse(any(f.startswith('logs/') for f in files))
        self.invoke('review','codex','--context','logs/memory-hits.jsonl',ok=False)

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
        prompt, files, _ = self.invoke("review", "codex")
        self.assertIn(public, files)
        self.assertIn("Example proposal", prompt)
        self.assertNotIn(report, files)
        self.assertNotIn("PRIVATE_REPORT", prompt)
        for args in (("ask", "codex", "--brief", report),
                     ("review", "codex", "--context", report),
                     ("plan-review", "codex", report)):
            self.assertIn("excluded", self.invoke(*args, ok=False))

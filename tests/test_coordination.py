import json
import os
from pathlib import Path
import tempfile
import subprocess
import unittest

from cli_support import ah_args, directory_link, file_link, test_env

ROOT = Path(__file__).resolve().parents[1]


class Coordination(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.project = self.home / "project"
        self.project.mkdir()

    def cli(self, *args, ok=True):
        env = test_env(dict(HOME=str(self.home), PATH=os.environ["PATH"]))
        result = subprocess.run(ah_args(*args), cwd=self.project, env=env,
                                encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def write(self, name, data):
        p = self.home / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data if isinstance(data, str) else json.dumps(data))
        return p

    def test_routing(self):
        def run(*args):
            return json.loads(self.cli("route", *args))
        for t, model in zip(("light", "standard", "deep"), ("sonnet", "sonnet", "opus")):
            self.assertEqual(run("claude", t)["worker"], model)
        self.assertEqual(run("codex", "deep")["effort"], "high")
        self.assertEqual(run("agy", "deep")["plan_critics"], 4)
        self.assertTrue(run("agy", "deep")["judge"])
        self.write("project/.harness/features.toml", 'idea_attack="auto" # yes\nplan_attack = "off"\nacceptance = "bogus"')
        self.write(".config/agent-harness/models.json", {"antigravity":{"deep":"custom"}})
        r = run("agy","deep")
        self.assertEqual((r["worker"], r["source"]), ("custom", "models.json"))
        self.assertFalse(r["judge"])
        self.assertEqual(r["features"], dict(idea_attack="auto",plan_attack="off",acceptance="manual"))
        self.write(".config/agent-harness/models.json", {"claude":{"standard":"$(unsafe)"}})
        self.cli("route","claude",ok=False)

    def test_feature_modes(self):
        names = ("idea_attack", "plan_attack", "outside", "second_opinion", "acceptance", "docs_sync")
        for mode in ("auto", "manual", "off"):
            with self.subTest(mode=mode):
                settings = dict.fromkeys(names, mode)
                self.write("project/.harness/features.toml",
                           "".join(f'{name} = "{value}"\n' for name, value in settings.items()))
                route = json.loads(self.cli("route", "codex", "standard"))
                self.assertEqual(route["features"], settings)

    def test_critic_contract(self):
        for name in ("entry/SKILL.md", "core/skills/plan/SKILL.md", "core/agents/plan-critic.md"):
            body = (ROOT / name).read_text().lower()
            for word in ("idea","judge","plan"):
                self.assertIn(word, body)
        self.cli("install","--target-home",str(self.home))
        for name in (".claude/agents/ah-plan-critic.md", ".codex/agents/ah-plan-critic.toml",
                     ".gemini/config/agents/ah-plan-critic.md"):
            profile = (self.home/name).read_text()
            for word in ("ACCEPT","OWNER","REJECT","No Finding 0","no new findings",".harness/skills/plan.md"):
                self.assertIn(word,profile)

    def test_cli_version_help_and_unsupported_commands(self):
        version = (ROOT / "VERSION").read_text().strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertEqual(self.cli("--version").strip(), f"Agent Harness {version}")
        self.assertIn("ah hooks", self.cli("--help"))
        for args in (("unsupported",), ("install", "--unknown"), ("hooks", "--unknown")):
            self.cli(*args, ok=False)
        self.assertEqual(list(self.home.iterdir()), [self.project])
        self.assertEqual(list(self.project.iterdir()), [])

    def test_existing_link_does_not_mix_releases(self):
        skill = self.home/".agents/skills/agent-harness"
        skill.parent.mkdir(parents=True)
        old = self.home/"old/entry"
        old.mkdir(parents=True)
        directory_link(skill, old)
        profile = self.write(".codex/agents/ah-reviewer.toml", '# agent-harness\nname = "ah-reviewer"\n')
        before = profile.read_bytes()
        args = ("install","--clients","codex","--target-home",self.home)
        self.assertIn("SKIP profiles",self.cli(*args))
        self.assertEqual(profile.read_bytes(), before)
        self.cli(*args,"--force")
        self.assertEqual(skill.resolve(), ROOT/"entry")
        self.assertTrue(old.is_dir())
        self.assertIn(ROOT.as_posix(), profile.read_text())

    def test_linked_feature_file_is_not_loaded(self):
        file = self.write("outside", 'plan_attack = "auto"')
        folder = self.project/".harness"
        folder.mkdir()
        file_link(folder/"features.toml", file)
        self.assertEqual(json.loads(self.cli("route","claude"))["features"],{})

    def test_linked_feature_directory_is_not_loaded(self):
        file = self.write("outside/features.toml", 'plan_attack = "auto"')
        directory_link(self.project/".harness", file.parent)
        self.assertEqual(json.loads(self.cli("route","claude"))["features"],{})

    def test_custom_config_directory(self):
        for key, client in (("CODEX_HOME", "codex"), ("CLAUDE_CONFIG_DIR", "claude")):
            folder = self.home / client
            subprocess.run(ah_args("install", "--clients", client), check=True, capture_output=True,
                           env=test_env(dict(PATH=os.environ["PATH"], HOME=str(self.home), **{key: str(folder)})))
            self.assertEqual(len(list((folder / "agents").glob("ah-*"))), 3)
            self.assertFalse((self.home / f".{client}" / "agents").exists())

    def test_custom_start_timeout_survives_repeat(self):
        self.cli("hooks", "--write", ".", "--start-only")
        paths = [self.project/p for p in (".codex/hooks.json",".claude/settings.local.json",".agents/hooks.json")]
        for p in paths:
            p.write_text(p.read_text().replace('"timeout": 5','"timeout": 10'))
        before = [p.read_bytes() for p in paths]
        self.cli("hooks", "--write", ".", "--dry-run")
        self.assertEqual(before, [p.read_bytes() for p in paths])
        self.cli("hooks","--write",".","--start-only")
        for p in paths:
            self.assertEqual(p.read_text().count("session-start"),1)
            self.assertIn('"timeout": 10',p.read_text())

    def test_recover_existing_start_duplicate_in_both_orders(self):
        self.cli("hooks", "--write", ".", "--start-only")
        path = self.project/".codex/hooks.json"
        group = json.loads(path.read_text())["hooks"]["SessionStart"][0]
        for times in ((10,5),(5,10)):
            groups = [{"hooks":[dict(group["hooks"][0], timeout=t)]} for t in times]
            for args in (("hooks", "--write", "."), ("hooks", "--write", ".", "--start-only")):
                path.write_text(json.dumps({"hooks":{"SessionStart":groups}}))
                self.cli(*args)
                fixed = path.read_bytes()
                self.cli(*args)
                self.assertEqual(path.read_bytes(),fixed)
                starts = json.loads(fixed)["hooks"]["SessionStart"]
                self.assertEqual([x["hooks"][0]["timeout"] for x in starts],[10])

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cli_support import ah_args, test_env

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core/scripts"))
import memory


class Workflows(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, check=True):
        return subprocess.run(ah_args(*args), cwd=self.root, check=check, capture_output=True,
                              encoding="utf-8", env=test_env(dict(os.environ, HARNESS_MEMORY_DIR=str(self.root))))

    def test_compact_preserves_loaded_cards(self):
        for role, tag, count in [('reviewer','acceptance',8), ('reviewer','audit',12),
                                 ('ui-reviewer','ui-audit',13), ('ui-reviewer','ui-sweep',6),
                                 ('ui-reviewer','ui-verify',4)]:
            args = ('cards', role, '--tags', tag, '--limit', '0')
            full = self.cli(*args).stdout
            compact = self.cli(*args, '--compact').stdout
            self.assertLess(len(compact), len(full))
            loads = (self.root/'memory-loads.jsonl').read_text().splitlines()
            cards = json.loads(loads[-1])['cards']
            self.assertEqual(cards, json.loads(loads[-2])['cards'])
            self.assertGreaterEqual(len(cards), count)
            for card in cards:
                self.assertIn('## Card: '+card+' [', compact)

    def test_hit_failure_is_visible(self):
        (self.root/'memory-hits.jsonl').mkdir()
        res = self.cli('hit','reviewer','full-replace-update-drops-fields',check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertNotIn('Recorded', res.stdout)

    def test_hook_switch_preserves_other_automation(self):
        other = {'matcher':'Bash','hooks':[{'type':'command','command':'my-tool'}]}
        settings = {'permissions':{},'hooks':{'PreToolUse':[other],'Stop':[other]}}
        path = self.root/'.claude/settings.local.json'
        path.parent.mkdir()
        path.write_text(json.dumps(settings))
        args = ('hooks','--write',str(self.root))
        self.cli(*args)
        self.cli(*args)
        self.assertEqual(len(json.loads(path.read_text())['hooks']['PreToolUse']),2)
        self.cli(*args,'--start-only')
        result = json.loads(path.read_text())
        self.assertEqual(len(result['hooks'].pop('SessionStart')),1)
        self.assertEqual(result,settings)
        for file in ['.agents/hooks.json','.codex/hooks.json']:
            body = (self.root/file).read_text()
            self.assertNotIn('PreToolUse',body)
            self.assertEqual(body.count('session-start'),1)

    def test_invalid_settings_preserved_before_any_write(self):
        file = self.root/'.codex/hooks.json'
        file.parent.mkdir()
        file.write_text('{bad')
        self.assertNotEqual(self.cli('hooks','--write',str(self.root),check=False).returncode,0)
        self.assertEqual(file.read_text(),'{bad')
        self.assertFalse((self.root/'.agents/hooks.json').exists())

    def test_hook_conflicts_do_not_overwrite_user_commands(self):
        path = self.root / ".agents/hooks.json"
        path.parent.mkdir()
        custom = {"PreToolUse": [{"hooks": [{"type": "command", "command": "custom"}]}]}
        for key in ("agent-harness-start", "agent-harness-guard"):
            before = json.dumps({key: custom})
            path.write_text(before)
            for mode in ([], ["--start-only"]):
                result = self.cli("hooks", "--write", self.root, *mode, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(path.read_text(), before)
        duplicate = '{"custom": 1, "custom": 2}'
        path.write_text(duplicate)
        self.assertNotEqual(self.cli("hooks", "--write", self.root, check=False).returncode, 0)
        self.assertEqual(path.read_text(), duplicate)

    def test_move_installation_then_switch_to_start_only(self):
        args = ('hooks','--write',str(self.root))
        self.cli(*args)
        for file in ['.claude/settings.local.json','.codex/hooks.json','.agents/hooks.json']:
            path = self.root/file
            moved = "D:/other path/harness" if os.name == "nt" else "/other path/harness"
            path.write_text(path.read_text().replace(ROOT.as_posix(), moved))
        self.cli(*args,'--start-only')
        for file in ['.claude/settings.local.json','.codex/hooks.json','.agents/hooks.json']:
            config = (self.root/file).read_text()
            self.assertNotIn('/other path/',config)
            self.assertEqual(config.count('session-start'),1)
            self.assertNotIn('pre-command',config)

    def test_three_hits_promote_a_lesson(self):
        row = dict(role='reviewer',card_id='lessons/success-message-effect-missing')
        (self.root/'memory-hits.jsonl').write_text((json.dumps(row)+'\n')*3)
        audit = json.loads(self.cli('audit','reviewer','--json').stdout)
        self.assertIn(dict(id=row['card_id'],hits=3), audit['roles'][0]['promote'])

    def test_memory_digest_tracks_text_not_query_or_just_ids(self):
        log = self.root / "memory-loads.jsonl"
        log.write_text('{"role":"plan-critic","mode":"targeted","cards":[]}\n')
        query = "retry privateQueryMarker"
        bundle = memory.select_cards(memory.SPECIALISTS, "plan-critic", query=query, compact=True)
        changed = dict(bundle, rendered=bundle["rendered"] + "Уточнение\n")
        with patch.dict(os.environ, HARNESS_MEMORY_DIR=str(self.root)):
            memory.log_load(bundle)
            memory.log_load(changed)
        self.assertNotIn("privateQueryMarker", log.read_text())
        _, before, after = map(json.loads, log.read_text().splitlines())
        self.assertEqual(before["cards"], after["cards"])
        for row, source in ((before, bundle), (after, changed)):
            self.assertEqual(row["memory_sha256"], hashlib.sha256(source["rendered"].encode()).hexdigest())
        audit = json.loads(self.cli("audit", "plan-critic", "--json").stdout)
        self.assertEqual(audit["roles"][0]["targeted_loads"], 3)

    def test_domain_queries_load_real_lessons(self):
        for role, query, expected in [
            ('reviewer','migration','bitter_lessons/schema-change-misses-old-database'),
            ('plan-critic','retry','lessons/retry-count-shorter-than-outage'),
            ('plan-critic','stale response','lessons/late-result-of-old-attempt'),
            ('plan-critic','another request completes before the first','lessons/late-result-of-old-attempt'),
            ('reviewer','external status','lessons/external-status-has-more-values'),
            ('reviewer','provider returns error and result together','lessons/external-status-has-more-values'),
            ('plan-critic','upgrade requires engineer changing settings','lessons/manual-step-to-remember'),
            ('security-reviewer','share diagnostics bundle outside project','lessons/sanitized-copy-keeps-data'),
            ('security-reviewer','ssrf','lessons/ssrf-guard-dns-and-redirect'),
            ('ui-reviewer','focus','lessons/key-handler-swallows-other-keys'),
        ]:
            bundle = self.cli('cards',role,query,'--compact').stdout
            self.assertIn(f'## Card: {expected} [selected]',bundle)

    def test_user_profiles_survive_project_setup(self):
        profile = self.root/'.codex/agents/ah-custom.toml'
        profile.parent.mkdir(parents=True)
        profile.write_text('# custom')
        self.cli('hooks','--clients','claude','--write',str(self.root))
        self.assertEqual(profile.read_text(),'# custom')

    def test_compact_miss_and_selective_statistics(self):
        miss = self.cli("cards","reviewer","zzzzzz","--compact").stdout
        self.assertIn("loaded=4/65",miss)
        self.assertIn("matched=0",miss)
        self.assertIn("1-line catalog",miss)
        self.cli("cards","reviewer","--all-cards","--no-budget")
        self.cli("cards","reviewer","migration","--compact")
        report = json.loads(self.cli("audit","reviewer","--json").stdout)["roles"][0]
        self.assertEqual(report["full_loads"],1)
        self.assertEqual(report["targeted_loads"],2)
        self.assertGreater(len(report["unseen"]),0)
        self.assertEqual(report["selected_counts"]["bitter_lessons/schema-change-misses-old-database"],1)
        self.assertNotIn("bitter_lessons/full-replace-update-drops-fields",report["selected_counts"])

    def test_load_log_rollover_preserves_hits(self):
        log = self.root/'memory-loads.jsonl'
        log.write_text(' ' * (1024*1024+1))
        self.cli('hit','reviewer','full-replace-update-drops-fields')
        self.cli('cards','reviewer','migration')
        self.assertLess(log.stat().st_size,4096)
        self.assertTrue((self.root/'memory-hits.jsonl').is_file())

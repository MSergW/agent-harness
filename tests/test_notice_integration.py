"""Disposable installation, dispatch and fallback across the CLI boundary."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess as sp
import tempfile
import unittest

from cli_support import test_env
from test_notice_session import PROMPT, item

ROOT = Path(__file__).resolve().parents[1]


def selector(key, role="general-purpose"):
    fields = item(key)
    for name in ("model", "effort", "prompt_sha256"):
        del fields[name]
    return dict(fields, step="2b", role=role, prompt=PROMPT)


@unittest.skipUnless(os.name == "posix", "POSIX session adapter")
class Installation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        # Never pass profile overrides such as CLAUDE_CONFIG_DIR to the installer.
        self.env = test_env(dict(HOME=str(home), PATH=os.environ["PATH"]))
        self.project = home / "project"
        self.project.mkdir()
        self.root = home / "owner's install"
        for name in ("bin", "entry", "core", "tools"):
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy(ROOT / "VERSION", self.root)
        self.ah = str(self.root / "bin/ah")
        self.hook = self.root / "core/hooks/notice.py"
        self.plan = self.project / "steps.md"
        self.plan.write_text("- [ ] 2b. [deep] Read sample\n")
        self.args = [self.ah, "notice", "claude", "--plan", str(self.plan)]
        self.payload = json.dumps([selector("a"), selector("b", "Explore")]).encode()
        self.calls = json.loads(sp.check_output(self.args + ["--preview"], input=self.payload,
                                               cwd=self.project, env=self.env))

    def start(self, *options):
        proc = sp.Popen(self.args + list(options), stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE,
                        cwd=self.project, env=self.env)
        self.addCleanup(self.close, proc)
        proc.stdin.write(self.payload)
        proc.stdin.close()
        ready = json.loads(proc.stderr.readline())
        self.session = ready["session_id"]
        self.settings = Path(ready["settings"])
        raw = self.settings.read_text()
        self.assertNotIn(PROMPT, raw)
        self.command = json.loads(raw)["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        return proc

    @staticmethod
    def close(proc):
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        proc.wait(timeout=8)
        proc.stdout.close()
        proc.stderr.close()

    def call(self, index, **changes):
        event = dict(tool_name="Agent", hook_event_name="PreToolUse", tool_use_id=str(index),
                     session_id=self.session, cwd=str(self.project),
                     tool_input=dict(self.calls[index], **changes))
        result = sp.check_output(["/bin/sh", "-c", self.command], input=json.dumps(event).encode(),
                                 timeout=5, cwd=self.project, env=self.env)
        return json.loads(result)["hookSpecificOutput"]["permissionDecision"] if result else "neutral"

    def test_install_upgrade_removal_and_stale_client(self):
        cfg = self.project / ".claude/settings.local.json"
        cfg.parent.mkdir()
        custom = {"matcher": "^Agent$", "hooks": [{"type": "command", "command": "true"}]}
        cfg.write_text(json.dumps({"hooks": {"PreToolUse": [custom]}}))
        for _ in range(2):
            for args in (["install"], ["hooks", "--write", "."]):
                sp.check_output([self.ah, *args, "--clients", "claude"], cwd=self.project, env=self.env)
        profile = Path(self.env["HOME"]) / ".claude"
        self.assertEqual((profile / "skills/agent-harness").resolve(), self.root / "entry")
        self.assertEqual({p.name for p in (profile / "agents").iterdir()},
                         {"ah-plan-critic.md", "ah-reviewer.md", "ah-security-reviewer.md"})
        original = cfg.read_bytes()
        self.assertIn(custom, json.loads(original)["hooks"]["PreToolUse"])
        hook = self.hook.read_bytes()
        self.hook.unlink()
        for damaged in (None, b"# legacy hook\n"):
            if damaged:
                self.hook.write_bytes(damaged)
            out = sp.run(self.args, input=self.payload, cwd=self.project, env=self.env, capture_output=True)
            self.assertEqual(out.returncode, 2)
            self.assertNotIn(b"session_id", out.stderr)
        self.hook.write_bytes(hook)
        proc = self.start()
        self.hook.write_text("# downgraded dispatcher\n")
        self.assertEqual(self.call(0, model="sonnet"), "deny")
        self.assertEqual(self.call(0, subagent_type="Explore"), "deny")
        self.assertEqual(self.call(0, description="ordinary"), "neutral")
        self.assertEqual(self.call(0), "neutral")
        self.hook.unlink()
        self.assertEqual(self.call(1), "neutral")
        self.assertEqual(proc.wait(timeout=5), 1)
        self.assertEqual(len(proc.stdout.readlines()), 2)
        self.assertFalse(self.settings.exists())
        self.assertEqual(self.call(1), "deny")
        self.assertEqual(self.call(1, description="ordinary"), "neutral")
        self.assertEqual(cfg.read_bytes(), original)

    def test_stale_plan(self):
        proc = self.start("--timeout", "2")
        self.plan.write_text("- [x] 2b. [deep] Read sample\n")
        self.assertEqual(self.call(0), "deny")
        self.plan.unlink()
        self.assertEqual(self.call(1), "deny")
        self.assertEqual(proc.wait(timeout=5), 1)
        self.assertFalse(proc.stdout.read())
        self.assertIn(b"Plan changed", proc.stderr.read())

    def test_queued_fallback(self):
        # Replace only the disposable build step. The helper hangs after startup.
        panel = self.root / "core/scripts/notice_panel.py"
        fake = self.root / "stall"
        fake.write_text("#!/bin/sh\necho ready\nexec /bin/sleep 15\n")
        fake.chmod(0o700)
        with panel.open("a") as out:
            out.write(f"\nsys.platform = 'darwin'\ndef _build(root, env): return {str(fake)!r}\n")
        proc = self.start("--panel")
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(self.call, [0, 1])), ["neutral", "neutral"])
        self.assertEqual(proc.wait(timeout=5), 0)
        self.assertEqual(len(proc.stdout.readlines()), 2)
        self.assertEqual(proc.stderr.read().count(b"panel=fallback reason=timeout"), 2)

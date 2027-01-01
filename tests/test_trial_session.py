"""Offline probes for guided Claude calls and the public PR command."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch

from cli_support import ah_args
from test_notice_pr import report, encode, attempt
from tools import claude_trial as trial
from tools import trial_observer as observer


@unittest.skipUnless(os.name == "posix", "POSIX terminal transport")
class PRCommand(unittest.TestCase):
    def run_cli(self, item, *args, stdout=sp.PIPE):
        return sp.run(ah_args("notice", "pr", *args), input=encode(item), stdout=stdout,
                      stderr=sp.PIPE, timeout=5)

    def test_synchronous_output_and_invalid_latest_attempt(self):
        for language, phrase in (("en", "before opening PR"), ("ru", "перед открытием PR")):
            result = self.run_cli(report(), "--language", language)
            self.assertEqual((result.returncode, result.stderr), (0, b""))
            self.assertIn(phrase, result.stdout.decode())
            self.assertEqual(len(result.stdout.splitlines()), 1)
        for args in (["--preview"], ["--plan", "unused"], ["--timeout", "2"]):
            self.assertEqual(self.run_cli(report(), *args).returncode, 2)
        stale = report(checks=[attempt(), attempt("INTERRUPTED")])
        denied = self.run_cli(stale)
        self.assertEqual((denied.returncode, denied.stdout), (2, b""))

    def test_full_and_broken_terminal_stop(self):
        reader, writer = os.pipe()
        with os.fdopen(writer, "wb") as stream:
            try:
                os.set_blocking(writer, False)
                with self.assertRaises(BlockingIOError):
                    while True:
                        os.write(writer, b"x" * 4096)
                os.set_blocking(writer, True)
                blocked = self.run_cli(report(), stdout=stream)
                self.assertEqual(blocked.returncode, 1)
                self.assertIn(b"unknown", blocked.stderr)
            finally:
                os.close(reader)
            closed = self.run_cli(report(), stdout=stream)
            self.assertEqual(closed.returncode, 1)
            self.assertIn(b"unknown", closed.stderr)

    def test_panel_unavailable_keeps_terminal_notice(self):
        with patch("notice.write_line") as write, patch("notice.diagnostic") as log:
            panel = unittest.mock.Mock()
            panel.show.return_value = "timeout"
            trial.emit_pr(report(), "en", panel)
            self.assertIn("id=pr-open", write.call_args.args[1])
            self.assertIn("panel=fallback reason=timeout", log.call_args.args[0])


@unittest.skipUnless(os.name == "posix", "POSIX live trial")
class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "project"
        self.project.mkdir()
        (self.project / "work.md").write_text(trial.PLAN)
        with patch.object(Path, "home", return_value=self.root):
            _, self.call, self.fresh = trial.assignment(self.project, "en")
        self.marker = "0123456789abcdef"
        self.expected = dict(input="  " + self.marker + "  ", expected=self.marker)
        path = trial.configure(self.root, self.project, "session", self.call, self.marker)
        self.settings = json.loads(path.read_bytes())
        self.base = dict(session_id="session", cwd=str(self.project))

    def observe(self, kind, **data):
        observer.observe(self.root, dict(self.base, hook_event_name=kind, **data))

    def test_actual_agent_hook_attached_and_lab_tools_restricted(self):
        hooks = self.settings["hooks"]
        self.assertEqual(hooks["PreToolUse"][0]["matcher"], "^Agent$")
        self.assertEqual(self.call["description"], "ah-notice:trim")
        self.observe("PreToolUse", tool_name="Agent", tool_input=self.call)
        self.observe("PreToolUse", tool_name="Read", agent_id="a", tool_input={"file_path": "sample.txt"})
        for tool, args in (("Agent", dict(self.call, description="unmarked")),
                           ("Agent", dict(self.call, run_in_background=True)),
                           ("Read", {"file_path": "sample.txt"}),
                           ("Bash", {"command": observer.COMMAND + " && echo more"}),
                           ("Bash", {"command": "git status"})):
            with self.subTest(tool=tool), self.assertRaises(ValueError):
                self.observe("PreToolUse", tool_name=tool, tool_input=args)
        with self.assertRaises(ValueError):
            self.observe("PreToolUse", agent_id="a", tool_name="Bash", tool_input={"command": observer.COMMAND})
        with self.assertRaises(ValueError):
            self.observe("SubagentStart", cwd="/different")

    def worker_chain(self):
        observer.record(self.root, "notice", call="one")
        self.observe("SubagentStart", agent_type=observer.ROLE, agent_id="a")
        self.observe("PostToolUse", tool_name="Read", agent_id="a", tool_response={"text": self.marker})
        text = json.dumps(self.expected)
        self.observe("SubagentStop", agent_id="a", last_assistant_message=text)
        self.observe("PostToolUse", tool_name="Agent", tool_use_id="one",
                     tool_response=dict(agentId="a", content=[dict(type="text", text=text)]))
        self.observe("PreToolUse", tool_name="Bash", tool_use_id="two", tool_input={"command": observer.COMMAND})
        return trial.history(self.root)

    def test_real_worker_chain_required(self):
        rows = self.worker_chain()
        for i, row in enumerate(rows):
            row["ns"] = i
        self.assertEqual(trial.proof(rows, self.marker), self.expected)
        for i in range(len(rows)):
            with self.assertRaises(ValueError):
                trial.proof(rows[:i] + rows[i+1:], self.marker)
        for index, change in [(1, dict(ns=0)), (2, dict(agent="other")), (3, dict(vector={})),
                              (4, dict(call="wrong")), (5, dict(call="one"))]:
            altered = rows.copy()
            altered[index] = dict(rows[index], **change)
            with self.assertRaises(ValueError):
                trial.proof(altered, self.marker)
        with self.assertRaises(ValueError):
            trial.proof(rows, "wrong")

    def test_open_stops_if_plan_changes_during_display(self):
        rows = self.worker_chain()
        with patch.object(trial, "emit_pr", side_effect=lambda *a: (self.project / "work.md").unlink()):
            with self.assertRaisesRegex(ValueError, "Stale trial"):
                trial.publish_trial(self.root, "open", "en", None, rows, self.marker, self.fresh)
        self.assertFalse((self.root / "git/pr.json").exists())
        self.assertNotIn("open-start", [r["event"] for r in trial.history(self.root)])

    def test_update_stops_if_hook_rejects_during_display(self):
        rows = self.worker_chain()
        with patch.object(trial, "emit_pr", side_effect=lambda *a: observer.record(self.root, "rejected")):
            with self.assertRaisesRegex(ValueError, "Stale trial"):
                trial.publish_trial(self.root, "update", "en", None, rows, self.marker, self.fresh)
        self.assertNotIn("push-start", [r["event"] for r in trial.history(self.root)])

    def test_shared_project_stops_before_launch(self):
        (self.project / "work.md").unlink()
        self.project.chmod(0o755)
        with patch("sys.argv", ["trial", "--live", "--project", str(self.project), "--action", "open"]), \
                patch("sys.stderr"), patch.object(trial, "interactive") as run:
            with self.assertRaises(SystemExit):
                trial.main()
            run.assert_not_called()

    def test_nonempty_project_stops_before_launch(self):
        with patch("sys.argv", ["trial", "--live", "--project", str(self.project), "--action", "open"]), \
                patch("sys.stderr"), patch.object(trial, "interactive") as run:
            with self.assertRaises(SystemExit):
                trial.main()
            run.assert_not_called()
        self.assertTrue(self.fresh())

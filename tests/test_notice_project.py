"""From CLI selectors to an ordinary project hook, with a simulated window."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch

from core.hooks import attempt
from core.scripts import notice
import install
import notice_plan
from notice_paths import exclusive


@unittest.skipUnless(os.name == "posix", "POSIX project hooks")
class ProjectNotices(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.base, self.project = root / "state", root / "project"
        self.base.mkdir(mode=0o700)
        self.settings = self.project / ".claude/settings.local.json"
        self.settings.parent.mkdir(parents=True)
        self.plan = self.project / "work.md"
        self.plan.write_bytes(b"- [ ] 2f. [standard] Check input")
        self.selector = dict(id="read", role="Explore", step="2f", scope="sample.txt",
                             purpose="Verify sample", prompt="PRIVATE", approval="owner-approved",
                             outside="declined", plan_attack="completed", second_opinion="unanswered")
        stack.enter_context(patch.object(sys, "platform", "darwin"))
        stack.enter_context(patch.object(Path, "home", return_value=root))
        stack.enter_context(patch.object(Path, "cwd", return_value=self.project))
        stack.enter_context(patch.dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project)))
        for module in (notice, attempt):
            stack.enter_context(patch.object(module, "private_base", return_value=self.base))
        self.panel = stack.enter_context(patch.object(attempt, "Panel")).return_value
        self.panel.show.return_value = "visible"
        self.settings.write_text(json.dumps(install.render_hook_config("claude", notices=True)))
        self.options = ("--plan", str(self.plan), "--arm-project")
        previous = signal.getsignal(signal.SIGALRM)
        stack.callback(signal.signal, signal.SIGALRM, previous)

    def cli(self, *args, status=0, data=None):
        stream = io.TextIOWrapper(io.BytesIO(json.dumps([self.selector]).encode() if data is None else data))
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["notice", "claude", *args]), patch.object(sys, "stdin", stream), \
                redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(notice.main(), status)
        self.assertNotIn("PRIVATE", err.getvalue())
        if status:
            self.assertFalse(out.getvalue())
        return out.getvalue()

    def dispatch(self, call, call_id="call"):
        data = dict(hook_event_name="PreToolUse", tool_name="Agent", tool_input=call,
                    session_id="session", tool_use_id=call_id, cwd=str(self.project))
        stream = io.TextIOWrapper(io.BytesIO(json.dumps(data).encode()))
        out = io.StringIO()
        with patch.object(sys, "stdin", stream), redirect_stdout(out), \
                patch.object(attempt, "preferred_language", return_value="ru"):
            attempt.main()
        return json.loads(out.getvalue()) if out.getvalue() else None

    def coordinate(self):
        self.settings.write_text(json.dumps(install.render_hook_config("claude", coordinate=True)))
        return ("--plan", str(self.plan), "--prepare-step", "2f", "--owner-approved",
                "--outside", "declined", "--plan-attack", "completed", "--second-opinion", "unanswered")

    def test_coordinator_prepares_without_json_and_only_finishes_after_displays(self):
        args = self.coordinate()
        lines = ("Explore | one.txt | Проверить | Read one.txt.\n"
                 "Explore | two.txt | Compare | Read two.txt and report a | b.\n").encode()
        prepared = json.loads(self.cli(*args, data=lines))
        first, second = prepared["calls"]
        self.assertNotEqual(first["description"], second["description"])
        self.assertEqual(second["prompt"], "Read two.txt and report a | b.")
        self.assertEqual(first["model"], "sonnet")
        end = ("--finish-batch", prepared["finish_token"], "--results-checked")
        self.cli(*end, status=2)
        self.assertIsNone(self.dispatch(first))
        self.assertIn("Проверить", self.panel.show.call_args.args[0])
        self.cli(*end, status=2)
        self.assertIsNone(self.dispatch(second, call_id="another"))
        self.assertIn("two.txt", self.panel.show.call_args.args[0])
        self.cli(*end)
        self.assertFalse(list(self.base.iterdir()))
        self.assertEqual(self.dispatch(first), attempt.DENY)

    def test_coordinator_requires_registration_decisions_and_complete_rows(self):
        valid = b"Explore | sample.txt | Read | Read sample.txt."
        original = self.settings.read_bytes()
        args = self.coordinate()
        for bad in (b"", valid + b"\n\n", b"Explore | Read", b"Explore|sample.txt|Read|", b"\xff",
                    valid + b"\ninvalid", valid + b"\v" + valid, valid + b" " * 131072):
            self.cli(*args, data=bad, status=2)
        self.cli(*args[:-1], "assumed", data=valid, status=2)
        for incomplete in (args[:-2], args[:4] + args[5:], ("--finish-batch", "id"),
                           ("--clear-project", "--results-checked"), args + ("--preview",),
                           args + ("--outside", "completed"), args + ("--prepare-step", "3")):
            with self.assertRaises(SystemExit):
                self.cli(*incomplete, data=valid)
        self.settings.write_bytes(original)
        self.cli(*args, data=valid, status=2)
        self.assertFalse(list(self.base.iterdir()))

    def test_hidden_final_window_leaves_recovery_to_owner(self):
        prepared = json.loads(self.cli(*self.coordinate(), data=b"Explore|sample.txt|Read|Read file"))
        self.panel.show.return_value = "hidden"
        self.assertEqual(self.dispatch(prepared["calls"][0]), attempt.DENY)
        self.cli("--finish-batch", prepared["finish_token"], "--results-checked", status=2)
        self.assertTrue(list(self.base.iterdir()))
        self.cli("--clear-project")
        self.assertFalse(list(self.base.iterdir()))

    def test_exact_window_replay_clear_and_unmarked_recovery(self):
        call, = json.loads(self.cli(*self.options))
        self.assertIsNone(self.dispatch(call))
        line, _ = self.panel.show.call_args.args
        for part in ("id=read", "шаг=2f", "объём=sample.txt", "цель=Verify sample", "количество=1",
                     "роль=Explore", "модель=sonnet", "effort не запрошен", "одобрение владельца",
                     "outside=отклонено", "plan_attack=выполнено", "second_opinion=без ответа"):
            self.assertIn(part, line)
        self.assertNotIn("PRIVATE", line)
        self.assertNotIn(call["description"], line)
        self.assertEqual(self.dispatch(call), attempt.DENY)
        self.cli("--clear-project")
        self.assertEqual(self.dispatch(call), attempt.DENY)
        self.panel.show.assert_called_once()
        self.assertIsNone(self.dispatch(dict(call, description="ordinary")))
        self.assertNotIn("id=read", self.panel.show.call_args.args[0])

    def test_changed_during_display_or_failed_window_spends_the_id(self):
        original = self.plan.read_bytes()
        for changed in (True, False):
            call, = json.loads(self.cli(*self.options))
            self.panel.show.return_value = "visible" if changed else "hidden"
            self.panel.close.side_effect = lambda: self.plan.write_bytes(b"edited") if changed else None
            self.assertEqual(self.dispatch(call), attempt.DENY)
            self.plan.write_bytes(original)
            self.assertEqual(self.dispatch(call), attempt.DENY)
            self.panel.show.assert_called_once()
            self.panel.reset_mock()
            self.cli("--clear-project")

    def test_unavailable_registration_and_replacement_during_generation(self):
        valid = self.settings.read_bytes()
        for content in (b"{}", valid.replace(b"attempt.py", b"old.py"),
                        b'{"disableAllHooks":true,' + valid[1:]):
            self.settings.write_bytes(content)
            self.cli(*self.options, status=2)
        self.settings.write_bytes(valid)
        original = notice_plan.snapshot

        def replace(path, data):
            result = original(path, data)
            path.write_bytes(b"other")
            return result

        with patch.object(notice_plan, "snapshot", replace):
            self.cli(*self.options, status=2)
        self.assertFalse(list(self.base.iterdir()))

    def test_busy_window_prevents_clear_and_times_out_before_reservation(self):
        call, = json.loads(self.cli(*self.options))
        alarm = signal.alarm
        with exclusive(self.base), patch.object(signal, "alarm", side_effect=lambda n: alarm(min(n, 1))):
            self.cli("--clear-project", status=2)
            self.assertEqual(self.dispatch(call), attempt.DENY)
        self.panel.show.assert_not_called()
        self.assertIsNone(self.dispatch(call))

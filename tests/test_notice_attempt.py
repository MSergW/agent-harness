"""Project attempts are independent of coordinator declarations and tool permissions."""
from contextlib import redirect_stdout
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
from core.scripts import notice_batch as batch
from core.scripts.notice_plan import snapshot


def event(tool="Agent", **args):
    return dict(hook_event_name="PreToolUse", tool_name=tool, tool_input=args)


class Attempts(unittest.TestCase):
    def run_hook(self, data, result=True):
        stream = io.TextIOWrapper(io.BytesIO(data))
        output = io.StringIO()
        with patch.object(sys, "stdin", stream), redirect_stdout(output), \
                patch.object(signal, "signal"), patch.object(signal, "SIGALRM", 14, create=True), \
                patch.object(signal, "alarm", create=True) as alarm, \
                patch.object(attempt, "preferred_language", return_value="ru"), \
                patch.object(attempt, "present", return_value=result) as show:
            attempt.main()
        self.assertLess(alarm.call_args_list[0].args[0], 35)
        alarm.assert_called_with(0)
        if output.getvalue():
            self.assertEqual(json.loads(output.getvalue())["hookSpecificOutput"]["permissionDecision"], "deny")
        return show, bool(output.getvalue())

    def test_background_and_foreground_attempts_never_grant_permission(self):
        for background in (True, False):
            data = event(subagent_type="Explore", model="sonnet", prompt="PRIVATE",
                         description="PRIVATE", run_in_background=background)
            show, denied = self.run_hook(json.dumps(data).encode())
            self.assertFalse(denied)
            line, lang, observed = show.call_args.args
            self.assertEqual(observed, data)
            self.assertEqual(lang, "ru")
            for part in ("роль=Explore", "sonnet", "количество=1"):
                self.assertIn(part, line)
            self.assertNotIn("PRIVATE", line)

    def test_unverified_fields_are_not_inferred_or_displayed(self):
        line = attempt.notice(event(subagent_type="PRIVATE", model="PRIVATE", effort="high",
                                    approval="approved", description="ah-notice:PRIVATE"), "en")
        self.assertIn("role=unknown", line)
        self.assertIn("model=unknown", line)
        for part in ("PRIVATE", "high", "approved"):
            self.assertNotIn(part, line)

    def test_direct_publication_attempts_only(self):
        for command, expected in (("  git  push origin PRIVATE", "May update"),
                                  ("git push>PRIVATE", "May update"),
                                  ("gh pr create<PRIVATE", "open a PR"),
                                  ("gh pr create --title PRIVATE", "open a PR"),
                                  ('"/Users/a b/bin/ah" pr open --title PRIVATE', "open a PR"),
                                  ("./bin/ah pr open --title PRIVATE", "open a PR")):
            line = attempt.notice(event("Bash", command=command), "en")
            self.assertIn(expected, line)
            self.assertNotIn("PRIVATE", line)
        for command in ("gh pr list", "echo git push", "git pushy", "make check"):
            show, denied = self.run_hook(json.dumps(event("Bash", command=command)).encode())
            show.assert_not_called()
            self.assertFalse(denied)

    def test_unavailable_panel_and_malformed_input_deny(self):
        data = json.dumps(event()).encode()
        show, denied = self.run_hook(data, False)
        self.assertTrue(denied)
        show.assert_called_once()
        for bad in (b'{', b'{"a":1,"a":2}', b' ' * attempt.LIMIT + data,
                    json.dumps(event("Bash")).encode(), b'\xff'):
            show, denied = self.run_hook(bad)
            show.assert_not_called()
            self.assertTrue(denied)

    @unittest.skipUnless(os.name == "posix", "POSIX private project batches")
    def test_failed_or_interrupted_last_panel_prevents_finish(self):
        selector = dict(id="read", role="Explore", step="2g", scope="src", purpose="Check input",
                        prompt="inspect", approval="owner-approved", outside="off",
                        plan_attack="completed", second_opinion="declined")
        for outcome in ("hidden", "interrupted", "stale", "visible"):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                base = root / "private"
                base.mkdir(mode=0o700)
                plan = root / "plan.md"
                plan.write_bytes(b"- [ ] 2g. [deep] Check input\n")
                with patch.object(Path, "home", return_value=root):
                    items, calls, digest = snapshot(plan, json.dumps([selector]).encode())
                token = batch.arm(base, root, plan, digest, items, 60, coordinator=True)
                calls[0]["description"] = f"ah-work:{token}:read"
                observed = dict(event(**calls[0]), cwd=str(root), session_id="session", tool_use_id="call")

                with patch.dict(os.environ, CLAUDE_PROJECT_DIR=str(root)), \
                        patch.object(attempt, "private_base", return_value=base), \
                        patch.object(attempt, "Panel") as panel:
                    panel.return_value.show.return_value = "hidden" if outcome == "hidden" else "visible"
                    if outcome == "interrupted":
                        panel.return_value.close.side_effect = TimeoutError
                        with self.assertRaises(TimeoutError):
                            attempt.present("", "en", observed)
                    elif outcome == "stale":
                        panel.return_value.close.side_effect = lambda: plan.write_bytes(b"edited")
                        with self.assertRaises(ValueError):
                            attempt.present("", "en", observed)
                        plan.write_bytes(b"- [ ] 2g. [deep] Check input\n")
                    else:
                        self.assertEqual(attempt.present("", "en", observed), outcome == "visible")
                    panel.return_value.close.assert_called_once()

                if outcome == "visible":
                    batch.finish(base, root, token)
                    self.assertFalse(list(base.iterdir()))
                else:
                    with self.assertRaises(ValueError):
                        batch.finish(base, root, token)
                    with self.assertRaises(ValueError):
                        batch.claim(base, root, observed)

    @unittest.skipUnless(sys.platform == "darwin", "macOS project hook")
    def test_stalled_build_denies_and_cleans_up(self):
        import time
        real_alarm = signal.alarm
        previous = signal.getsignal(signal.SIGALRM)
        stream = io.TextIOWrapper(io.BytesIO(json.dumps(event()).encode()))
        output = io.StringIO()
        try:
            with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "stdin", stream), \
                    patch.object(attempt, "private_base", return_value=Path(tmp)), \
                    patch("notice_panel._build", side_effect=lambda *_: time.sleep(4)), \
                    patch.object(signal, "alarm", side_effect=lambda n: real_alarm(min(n, 1))), \
                    redirect_stdout(output):
                attempt.main()
                self.assertEqual(list(Path(tmp).iterdir()), [])
                self.assertEqual(json.loads(output.getvalue()), attempt.DENY)
        finally:
            signal.signal(signal.SIGALRM, previous)

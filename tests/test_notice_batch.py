"""Offline checks for project-wide reservation and replay semantics."""
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from core.scripts import notice_batch as batch
from core.scripts.notice_plan import snapshot


@unittest.skipUnless(os.name == "posix", "POSIX private project batches")
class NoticeBatch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.project, self.base = root / "project", root / "private"
        self.project.mkdir()
        self.base.mkdir(mode=0o700)
        self.plan = self.project / "plan.md"
        self.plan.write_bytes(b"- [ ] 2f. [deep] Check input\r\n")
        selector = dict(id="read", role="Explore", step="2f", scope="src", purpose="Check input",
                        prompt="  PRIVATE Проверить\n", approval="owner-approved", outside="declined",
                        plan_attack="completed", second_opinion="unanswered")
        data = json.dumps([selector, dict(selector, id="next", role="ah-plan-reader")]).encode()
        with patch.object(Path, "home", return_value=root):
            self.items, calls, self.digest = snapshot(self.plan, data)
        self.calls = dict(zip(self.items, calls))

    def arm(self, ttl=300, **options):
        self.token = batch.arm(self.base, self.project, self.plan, self.digest, self.items, ttl, **options)
        self.path, = self.base.iterdir()

    def event(self, key="read", **changes):
        args = dict(self.calls[key], description=f"ah-work:{self.token}:{key}")
        args.update(changes)
        return dict(tool_input=args, tool_name="Agent", hook_event_name="PreToolUse",
                    cwd=str(self.project), session_id="PRIVATE-session", tool_use_id="PRIVATE-" + key)

    def claim(self, event):
        return batch.claim(self.base, self.project, event)

    def assert_unfinished(self, token):
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            batch.finish(self.base, self.project, token)
        self.assertEqual(self.path.read_bytes(), before)

    def test_finish_requires_coordinator_token_and_all_displays(self):
        self.arm(coordinator=True)
        self.assert_unfinished(self.token)
        for key in self.items:
            _, verify = self.claim(self.event(key))
            verify()
            self.assert_unfinished(self.token)
            verify(displayed=True)
        self.assert_unfinished("0" * 32)
        # A coordinator may update the checklist after checking the workers.
        self.plan.write_bytes(b"- [x] 2f. [deep] Check input\n")
        batch.finish(self.base, self.project, self.token)
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            batch.finish(self.base, self.project, self.token)

    def test_manual_batches_still_require_explicit_clear(self):
        self.arm()
        for key in self.items:
            _, verify = self.claim(self.event(key))
            verify(displayed=True)
        self.assertNotIn("displayed", json.loads(self.path.read_bytes()))
        self.assert_unfinished(self.token)

    def test_expired_or_inconsistent_receipts_cannot_finish(self):
        with patch.object(batch.time, "time_ns", return_value=0):
            self.arm(ttl=1, coordinator=True)
            for key in self.items:
                _, verify = self.claim(self.event(key))
                verify(displayed=True)
        with patch.object(batch.time, "time_ns", return_value=10**9):
            self.assert_unfinished(self.token)
        state = json.loads(self.path.read_bytes())
        with patch.object(batch.time, "time_ns", return_value=0):
            for changes in (dict(coordinator=1), dict(spent={"read": state["spent"]["read"]}),
                            dict(displayed=dict(state["displayed"], read=state["spent"]["next"]))):
                self.path.write_text(json.dumps(dict(state, **changes)), encoding="utf-8")
                self.assert_unfinished(self.token)

    def test_interrupted_display_cannot_replace_new_batch(self):
        self.arm(coordinator=True)
        old = self.token
        _, verify = self.claim(self.event())
        batch.clear(self.base, self.project)
        self.arm(coordinator=True)
        for key in self.items:
            _, current = self.claim(self.event(key))
            current(displayed=True)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            verify(displayed=True)
        self.assertEqual(self.path.read_bytes(), before)
        self.assert_unfinished(old)
        batch.finish(self.base, self.project, self.token)

    def test_unsaved_receipt_remains_spent(self):
        self.arm(coordinator=True)
        _, verify = self.claim(self.event())
        with patch.object(os, "replace", side_effect=OSError), self.assertRaises(OSError):
            verify(displayed=True)
        with self.assertRaises(ValueError):
            self.claim(self.event())
        _, verify = self.claim(self.event("next"))
        verify(displayed=True)
        self.assert_unfinished(self.token)

    def test_only_exact_foreground_match_binds_session(self):
        self.arm()
        valid = self.event()
        for change in (dict(hook_event_name="PostToolUse"), dict(tool_name="Task"),
                       dict(cwd=str(self.project.parent)), dict(session_id=" "), dict(tool_use_id=None)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.claim(dict(valid, **change))
        for change in (dict(description="ordinary"), dict(description="ah-notice:read"),
                       dict(description="ah-work:wrong:read"), dict(description=f"ah-work:{self.token}:none"),
                       dict(model="sonnet"), dict(subagent_type="Plan"), dict(prompt="PRIVATE Проверить\n"),
                       dict(run_in_background=True), dict(run_in_background=0), dict(effort=None)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.claim(dict(self.event(**change), session_id="other"))
        for field in valid["tool_input"]:
            partial = self.event()
            del partial["tool_input"][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.claim(partial)
        self.assertEqual(self.claim(self.event(run_in_background=False))[0], self.items["read"])

    def test_spent_even_without_window_and_until_clear(self):
        self.arm()
        first, second = self.event(), self.event("next")
        self.claim(first)
        for replay in (first, dict(first, tool_use_id="fresh"), dict(second, session_id="other"),
                       dict(second, tool_use_id=first["tool_use_id"])):
            with self.assertRaises(ValueError):
                self.claim(replay)
        self.assertEqual(self.claim(second)[0], self.items["next"])
        with self.assertRaises(ValueError):
            self.arm()
        ordinary = self.event(description="ordinary")
        with self.assertRaises(ValueError):
            self.claim(ordinary)
        batch.clear(self.base, self.project)
        batch.clear(self.base, self.project)
        self.assertIsNone(self.claim(ordinary))
        with self.assertRaises(ValueError):
            self.claim(first)
        self.arm()
        with self.assertRaises(ValueError):
            self.claim(first)

    def test_directory_alias_cannot_escape_or_replace_project_restriction(self):
        alias = self.project.with_name("PROJECT")
        if not alias.exists():
            alias.symlink_to(self.project, target_is_directory=True)
        self.assertTrue(alias.samefile(self.project))
        self.arm()
        unmarked = self.event(description="ordinary")
        with self.assertRaises(ValueError):
            batch.claim(self.base, alias, unmarked)
        with self.assertRaises(ValueError):
            batch.arm(self.base, alias, alias / self.plan.name, self.digest, self.items, 300)
        event = dict(self.event(), cwd=str(alias))
        self.assertEqual(batch.claim(self.base, alias, event)[0], self.items["read"])
        batch.clear(self.base, alias)
        self.assertIsNone(self.claim(unmarked))

    def test_private_atomic_state_and_project_isolation(self):
        self.arm()
        event = self.event()
        with self.assertRaises(ValueError):
            batch.claim(self.base, self.project.parent, event)
        before = self.path.read_bytes()
        with patch.object(os, "replace", side_effect=OSError), self.assertRaises(OSError):
            self.claim(event)
        self.assertEqual(list(self.base.iterdir()), [self.path])
        self.assertEqual(before, self.path.read_bytes())
        self.claim(event)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertNotIn(b"PRIVATE", before + self.path.read_bytes())

    def test_check_plan_at_arm_claim_and_after_reservation(self):
        original = self.plan.read_bytes()
        self.plan.write_bytes(original.replace(b"\r\n", b"\n"))
        with self.assertRaises(ValueError):
            self.arm()
        self.plan.write_bytes(original)
        self.arm()
        _, verify = self.claim(self.event())
        verify()
        self.plan.write_bytes(original.replace(b"\r\n", b"\n"))
        with self.assertRaises(ValueError):
            verify()
        with self.assertRaises(ValueError):
            self.claim(self.event("next"))
        self.plan.unlink()
        with self.assertRaises(ValueError):
            verify()

    def test_bounded_lifetime_without_implicit_recovery(self):
        for ttl in (0, True, 3601):
            with self.assertRaises(ValueError):
                self.arm(ttl)
        with patch.object(batch.time, "time_ns", return_value=0):
            self.arm(ttl=1)
            _, verify = self.claim(self.event())
        with patch.object(batch.time, "time_ns", return_value=10**9):
            with self.assertRaises(ValueError):
                verify()
            with self.assertRaises(ValueError):
                self.claim(self.event("next"))
            with self.assertRaises(ValueError):
                self.arm()

    def test_reject_plan_outside_project(self):
        outside = self.project.parent / "plan.md"
        outside.write_bytes(self.plan.read_bytes())
        for path in (outside, self.project / ".." / "plan.md", Path("plan.md")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                batch.arm(self.base, self.project, path, self.digest, self.items, 60)

    def test_corrupt_linked_or_public_state_never_falls_back(self):
        self.arm()
        original = self.path.read_bytes()
        for raw in (b"{", b'{"a":1,"a":2}', original.ljust(1024 * 1024, b" "),
                    original.replace(b"owner-approved", b"bad"),
                    original.replace(b'"spent":{}', b'"spent":{"extra":0}')):
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                self.claim(self.event())
        self.path.write_bytes(original)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.claim(self.event())
        self.path.chmod(0o600)
        other = self.project / "other"
        os.link(self.path, other)
        with self.assertRaises(ValueError):
            self.claim(self.event())
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaises(ValueError):
            self.claim(self.event())
        batch.clear(self.base, self.project)
        self.assertEqual(other.read_bytes(), original)

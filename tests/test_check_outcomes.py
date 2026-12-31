from __future__ import annotations

import unittest
from dataclasses import dataclass


APPROVED_AUDIT_SCOPE = {
    "src/app.py": None,
    "Makefile": None,
    "README.md": "documentation-only change",
}


@dataclass(frozen=True)
class CheckAttempt:
    result: str
    exit_code: int | None
    observations: dict[str, str]
    failures: tuple[str, ...]
    blockers: tuple[str, ...]
    gaps: tuple[str, ...]

    @property
    def permits_closure(self):
        return self.result in {"PASS", "PASS_WITH_GAPS"}


def project_check(
    exit_code, observations, *, paths=(), approved_scope=None, checkout_scope=None,
    exit_confirms_failure=False,
):
    """Aggregate structured observations from a synthetic project check."""
    failures = [check for check, status in observations.items() if status == "FAIL"]
    blockers = []
    gaps = []
    if exit_code is None:
        blockers.append("command interrupted")
    elif exit_code != 0:
        if exit_confirms_failure:
            failures.append("documented failure exit")
        elif not failures:
            blockers.append("ambiguous command exit")

    # A declared fixture emits results for tests and the audit. A project
    # without such a declaration can use its documented command directly.
    checks = dict.fromkeys(observations)
    if approved_scope is not None:
        checks.update(dict.fromkeys(("tests", "audit")))
    for check in checks:
        if observations.get(check) in {"PASS", "FAIL"}:
            continue
        if check in observations and observations[check] != "NOT CHECKED":
            blockers.append(f"{check}: ambiguous result")
        elif check != "audit":
            blockers.append(f"{check}: missing result")
        elif approved_scope is None:
            blockers.append("audit: missing scope declaration")
        elif paths and all(approved_scope.get(path) for path in paths):
            gaps.extend(f"audit: {approved_scope[path]}" for path in paths)
        elif paths and checkout_scope and all(checkout_scope.get(path) for path in paths):
            blockers.append("audit: checkout exclusion lacks independent approval")
        elif not paths or any(path not in approved_scope for path in paths):
            blockers.append("audit: unknown scope")
        else:
            blockers.append("audit: required result missing")

    if failures:
        result = "FAIL"
    elif blockers:
        result = "BLOCKED"
    elif gaps:
        result = "PASS_WITH_GAPS"
    else:
        result = "PASS"
    return CheckAttempt(
        result, exit_code, dict(observations), tuple(failures), tuple(blockers), tuple(gaps),
    )


class ProjectCheckOutcomeTest(unittest.TestCase):
    def setUp(self):
        self.skipped = {"tests": "PASS", "audit": "NOT CHECKED"}

    def test_ordinary_documented_check_needs_no_declaration(self):
        attempt = project_check(0, {})
        self.assertEqual(attempt.result, "PASS")
        self.assertTrue(attempt.permits_closure)

    def test_zero_exit_with_approved_exclusion_discloses_gap(self):
        attempt = project_check(
            0, self.skipped, paths=("README.md",), approved_scope=APPROVED_AUDIT_SCOPE,
        )
        self.assertEqual(attempt.result, "PASS_WITH_GAPS")
        self.assertTrue(attempt.permits_closure)
        self.assertEqual(attempt.exit_code, 0)
        self.assertEqual(attempt.observations, self.skipped)
        self.assertEqual(attempt.gaps, ("audit: documentation-only change",))

    def test_zero_exit_blocks_when_audit_scope_is_required_or_unknown(self):
        cases = (
            (("README.md", "Makefile"), APPROVED_AUDIT_SCOPE, "audit: required result missing"),
            (("other",), APPROVED_AUDIT_SCOPE, "audit: unknown scope"),
            (("README.md",), None, "audit: missing scope declaration"),
        )
        for paths, approved_scope, reason in cases:
            with self.subTest(paths=paths):
                attempt = project_check(0, self.skipped, paths=paths, approved_scope=approved_scope)
                self.assertEqual(attempt.result, "BLOCKED")
                self.assertFalse(attempt.permits_closure)
                self.assertIn(reason, attempt.blockers)

    def test_unexplained_coverage_cannot_hide_behind_an_exclusion(self):
        for extra in ({"lint": "NOT CHECKED"}, {"audit": "UNKNOWN"}):
            with self.subTest(extra=extra):
                attempt = project_check(
                    0, {**self.skipped, **extra}, paths=("README.md",),
                    approved_scope=APPROVED_AUDIT_SCOPE,
                )
                self.assertEqual(attempt.result, "BLOCKED")

    def test_branch_cannot_exempt_its_own_required_audit(self):
        checkout_scope = {**APPROVED_AUDIT_SCOPE, "Makefile": "proposed exemption"}
        attempt = project_check(
            0, self.skipped, paths=("Makefile",),
            approved_scope=APPROVED_AUDIT_SCOPE, checkout_scope=checkout_scope,
        )
        self.assertEqual(attempt.result, "BLOCKED")
        self.assertFalse(attempt.permits_closure)
        self.assertIn("audit: checkout exclusion lacks independent approval", attempt.blockers)

    def test_failure_wins_and_preserves_audit_reasons(self):
        failed_and_skipped = {**self.skipped, "tests": "FAIL"}
        for path, blockers, gaps in (
            ("Makefile", ("audit: required result missing",), ()),
            ("README.md", (), ("audit: documentation-only change",)),
        ):
            with self.subTest(path=path):
                attempt = project_check(
                    1, failed_and_skipped, paths=(path,), approved_scope=APPROVED_AUDIT_SCOPE,
                )
                self.assertEqual(attempt.result, "FAIL")
                self.assertFalse(attempt.permits_closure)
                self.assertEqual(attempt.observations, failed_and_skipped)
                self.assertEqual(attempt.failures, ("tests",))
                self.assertEqual(attempt.blockers, blockers)
                self.assertEqual(attempt.gaps, gaps)

    def test_ambiguous_exit_takes_precedence_over_an_excluded_gap(self):
        attempt = project_check(
            2, self.skipped, paths=("README.md",), approved_scope=APPROVED_AUDIT_SCOPE,
        )
        self.assertEqual(attempt.result, "BLOCKED")
        self.assertEqual(attempt.exit_code, 2)
        self.assertIn("ambiguous command exit", attempt.blockers)
        self.assertEqual(attempt.gaps, ("audit: documentation-only change",))

    def test_documented_failure_exit_confirms_failure(self):
        attempt = project_check(1, {}, exit_confirms_failure=True)
        self.assertEqual(attempt.result, "FAIL")
        self.assertEqual(attempt.exit_code, 1)

    def test_latest_attempt_controls_closure_and_keeps_history(self):
        context = {"paths": ("Makefile",), "approved_scope": APPROVED_AUDIT_SCOPE}
        observations = {"tests": "PASS", "audit": "PASS"}
        history = [project_check(0, observations, **context)]
        self.assertTrue(history[-1].permits_closure)

        del observations["audit"]
        history.append(project_check(None, observations, **context))
        self.assertFalse(history[-1].permits_closure)
        self.assertEqual(
            history[-1].blockers, ("command interrupted", "audit: required result missing"),
        )

        observations["audit"] = "PASS"
        history.append(project_check(0, observations, **context))
        self.assertTrue(history[-1].permits_closure)
        self.assertEqual([attempt.result for attempt in history], ["PASS", "BLOCKED", "PASS"])
        self.assertEqual(history[1].observations, {"tests": "PASS"})
        self.assertIsNone(history[1].exit_code)


if __name__ == "__main__":
    unittest.main()

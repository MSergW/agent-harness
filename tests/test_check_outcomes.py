from __future__ import annotations

import unittest
from dataclasses import dataclass


APPROVED_AUDIT_SCOPE = {
    "src/app.py": None,
    "Makefile": None,
    "README.md": "prose outside dependency audit",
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
    reported_paths=None, verified_paths=None, reporter_disputed=False,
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
    if checkout_scope is not None and checkout_scope != approved_scope:
        reporter_disputed = True
    audit_expected = (
        approved_scope is not None or reporter_disputed
        or reported_paths is not None or verified_paths is not None
    )
    if audit_expected:
        checks.update(dict.fromkeys(("tests", "audit")))
    for check in checks:
        status = observations.get(check, "NOT CHECKED")
        if status not in {"PASS", "FAIL", "NOT CHECKED"}:
            blockers.append(f"{check}: ambiguous result")
        elif status == "NOT CHECKED" and check != "audit":
            blockers.append(f"{check}: missing result")

    audit = observations.get("audit", "NOT CHECKED")
    if audit_expected or ("audit" in observations and audit == "NOT CHECKED"):
        # Only independent observations can settle a dispute about the reporter.
        covered = verified_paths
        if audit not in {"PASS", "FAIL"}:
            covered = ()
        elif covered is None and not reporter_disputed:
            covered = paths if reported_paths is None else reported_paths
        if covered is not None and not isinstance(covered, (tuple, list, set, frozenset)):
            blockers.append("audit: invalid coverage collection")
            covered = ()
        if not paths:
            blockers.append("audit: unknown scope")
        for path in paths:
            if approved_scope is None:
                blockers.append(f"audit: {path}: missing scope declaration")
            elif path not in approved_scope:
                blockers.append(f"audit: {path}: unknown scope")
            elif covered is not None and path in covered:
                continue
            elif approved_scope[path]:
                gaps.append(f"audit: {path}: {approved_scope[path]}")
            elif checkout_scope and checkout_scope.get(path):
                blockers.append(f"audit: {path}: checkout exclusion lacks independent approval")
            elif covered is None:
                blockers.append(f"audit: {path}: missing independent execution evidence")
            else:
                blockers.append(f"audit: {path}: required result missing")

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
        self.passed = {"tests": "PASS", "audit": "PASS"}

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
        self.assertEqual(attempt.gaps, ("audit: README.md: prose outside dependency audit",))

    def test_zero_exit_blocks_when_audit_scope_is_required_or_unknown(self):
        cases = (
            (("README.md", "Makefile"), APPROVED_AUDIT_SCOPE, "audit: Makefile: required result missing"),
            (("other",), APPROVED_AUDIT_SCOPE, "audit: other: unknown scope"),
            (("README.md",), None, "audit: README.md: missing scope declaration"),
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
        self.assertIn("audit: Makefile: checkout exclusion lacks independent approval", attempt.blockers)

    def test_passing_audit_with_disputed_scope_requires_execution_evidence(self):
        paths = ("Makefile", "src/app.py")
        context = {
            "paths": paths,
            "approved_scope": APPROVED_AUDIT_SCOPE,
            "checkout_scope": {**APPROVED_AUDIT_SCOPE, "Makefile": "proposed exemption"},
        }
        exemption = "audit: Makefile: checkout exclusion lacks independent approval"
        attempt = project_check(0, self.passed, **context)
        self.assertEqual(attempt.result, "BLOCKED")
        self.assertFalse(attempt.permits_closure)
        self.assertEqual(attempt.blockers, (
            exemption, "audit: src/app.py: missing independent execution evidence",
        ))

        history = [
            project_check(0, self.passed, **context, reported_paths=paths, verified_paths=verified)
            for verified in (paths, None, ("src/app.py",), paths)
        ]
        self.assertEqual([a.result for a in history], ["PASS", "BLOCKED", "BLOCKED", "PASS"])
        self.assertEqual(history[1].blockers, attempt.blockers)
        self.assertEqual(history[2].blockers, (exemption,))
        self.assertEqual(history[3].gaps, ())

    def test_disputed_reporter_cannot_prove_coverage_by_listing_every_path(self):
        attempt = project_check(
            0, self.passed, paths=("Makefile",), approved_scope=APPROVED_AUDIT_SCOPE,
            reported_paths=("Makefile",), reporter_disputed=True,
        )
        self.assertEqual(attempt.result, "BLOCKED")
        self.assertEqual(attempt.blockers, ("audit: Makefile: missing independent execution evidence",))

    def test_partial_pass_discloses_each_omission_even_when_tests_fail(self):
        for tests, expected in (("PASS", "BLOCKED"), ("FAIL", "FAIL")):
            with self.subTest(tests=tests):
                attempt = project_check(
                    0, {**self.passed, "tests": tests}, approved_scope=APPROVED_AUDIT_SCOPE,
                    paths=("README.md", "other", "Makefile", "src/app.py"),
                    reported_paths=("src/app.py",),
                )
                self.assertEqual(attempt.result, expected)
                self.assertEqual(attempt.blockers, (
                    "audit: other: unknown scope", "audit: Makefile: required result missing",
                ))
                self.assertEqual(attempt.gaps, ("audit: README.md: prose outside dependency audit",))

    def test_exclusion_applies_per_file_in_a_mixed_change(self):
        paths = ("README.md", "Makefile")
        for reported, expected in (((), "BLOCKED"), (("Makefile",), "PASS_WITH_GAPS"), (paths, "PASS")):
            with self.subTest(reported=reported):
                attempt = project_check(
                    0, self.passed, paths=paths, approved_scope=APPROVED_AUDIT_SCOPE,
                    reported_paths=reported,
                )
                self.assertEqual(attempt.result, expected)

    def test_partial_report_requires_known_scope(self):
        for paths, approved_scope in (((), APPROVED_AUDIT_SCOPE), (("Makefile",), None)):
            with self.subTest(paths=paths):
                attempt = project_check(
                    0, self.passed, paths=paths, approved_scope=approved_scope, reported_paths=(),
                )
                self.assertEqual(attempt.result, "BLOCKED")

    def test_single_string_cannot_establish_path_membership(self):
        for evidence in ({"verified_paths": "other/Makefile"}, {"reported_paths": "other/Makefile"}):
            with self.subTest(evidence=evidence):
                attempt = project_check(
                    0, self.passed, paths=("Makefile",), approved_scope=APPROVED_AUDIT_SCOPE,
                    **evidence,
                )
                self.assertEqual(attempt.result, "BLOCKED")

    def test_failure_wins_and_preserves_audit_reasons(self):
        failed_and_skipped = {**self.skipped, "tests": "FAIL"}
        for path, blockers, gaps in (
            ("Makefile", ("audit: Makefile: required result missing",), ()),
            ("README.md", (), ("audit: README.md: prose outside dependency audit",)),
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
        self.assertEqual(attempt.gaps, ("audit: README.md: prose outside dependency audit",))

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
            history[-1].blockers, ("command interrupted", "audit: Makefile: required result missing"),
        )

        observations["audit"] = "PASS"
        history.append(project_check(0, observations, **context))
        self.assertTrue(history[-1].permits_closure)
        self.assertEqual([attempt.result for attempt in history], ["PASS", "BLOCKED", "PASS"])
        self.assertEqual(history[1].observations, {"tests": "PASS"})
        self.assertIsNone(history[1].exit_code)


if __name__ == "__main__":
    unittest.main()

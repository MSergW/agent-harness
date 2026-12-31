# Desktop metadata and CI reuse for 2.3.1

Base 1275fdd28ce7c9ffcc6c3120ff856aa69d7dd7fd. Harness 5e00bf8d678aa1cf. Base suite passed on that release. Deep risk. No live installs, push or release in this scope.

## Decisions

The owner wants normal OS metadata to stop blocking updates and previously successful tests to count when the commit hash is unchanged. Finder created .DS_Store despite .gitignore during a real preview. Manual and tag runs 52884695054 and 52885679186 tested identical commits. Reuse the current fingerprint and transaction inventory and the GitHub Actions run and jobs APIs. No tree or ancestor comparison. Prove real edits still stop updates and missing evidence always starts tests.

A broad ignore could lose local work. Limit the exemption to ordinary untracked .DS_Store, Thumbs.db and desktop.ini with a single link, retaining structural and tracked file checks. A green run may have skipped jobs. Require the exact full successful matrix, keep explicit manual tests fresh and issue write permissions only for publication.

## Steps

- [x] 1. [deep] Adjust tools/bootstrap.py and tests/test_update.py, plus transaction.py only if needed. Preview, no-op and swap with nested metadata must work from an old clean fingerprint. Check link attacks, unrelated edits and ignored files, Git internals, failed updates and safe retirement. Keep verified inventory to avoid blindly deleting late files. Validate redirections before any Git invocation. Restore the original checkout only before commit. Test that a cleanup failure retains the new installation and journal with recovery guidance. Review by ah-reviewer and ah-security-reviewer.
- [x] 2. [deep] Update .github/workflows/test.yml, retry.yml as necessary and tests/test_ci.py. For newly pushed version tags only, use a read-only lookup in the same repository and workflow for the latest prior manual run at the full SHA. Verify completion, origin, attempt and all four actual offline jobs including test steps. Reject partial, stale, canceled, failed, ambiguous or incomplete evidence. Fall back to the full matrix on lookup errors. Report the source run. Publication requires a fresh successful matrix or validated reuse with intentionally skipped matrix. Keep tag creation checks and unassigned-runner retries. Test API fixtures, workflow gating and failures, including a release runner shortage after validated reuse. Revert to full testing if needed. Review by ah-reviewer and ah-security-reviewer.
- [x] 3. [standard] Update VERSION, CHANGELOG.md, both READMEs and docs/reference.md. Explain the standalone archive path from 2.3.0, supported metadata and full manual checks. Verify release notes, run offline transition and workflow probes, cross-step review by ah-reviewer and make check. Live GitHub execution requires separate publication authorization.

## Verification

- On macOS, make check ran 150 tests with one skip and no failures. Both workflows passed actionlint 1.7.9.
- An isolated 2.3.0 installation reproduced the metadata refusal. The new archive allowed preview and still rejected an unrelated .env file. A local release fixture covered upgrade, preserved client links, repeat update and downgrade.
- Read-only GitHub lookup for tag run 52885679186 selected manual run 52884695054. Changing one SHA character prevented reuse. Workflow execution and publication remain pending on GitHub.
- Independent functional and security reviews found no blockers. Duplicate step evidence now prevents reuse and has regression coverage.

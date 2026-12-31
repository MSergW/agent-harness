# CI reliability

The release commit passed the matrix, then two duplicate push runs waited for macOS capacity. GitHub reported a failed run with a cancelled job, no steps and a runner acquisition annotation.

1. [standard] Test branch pushes, PRs and manual requests. Replace stale runs without letting a retry cancel a fresh push. Link both READMEs to main status.
2. [standard] Use a separate completion workflow with no checkout. Retry a confirmed runner allocation failure once. Preserve manual cancellations and test failures.
3. [standard] Verify decisions with offline fixtures, review permissions and require a passing three-platform run before merging. Leave published tags intact.

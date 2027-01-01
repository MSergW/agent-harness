# Reuse a PR matrix after merge

Base f69bd77. Goal: avoid repeating four jobs on main and on its release tag when the PR and merge have the same Git tree. No change to publication authority, branch protection, runner selection or test scope. No cache or new trigger.

## Evidence and decisions

- PR #12 had a successful manual Test matrix on its head. GitHub and Git both show identical trees on its merge and second parent. The manual main run waited 15 minutes for macOS before a retry. The tests exercise disposable repositories. This optimization assumes checks still depend on checked-out files rather than commit identity or branch.
- Reuse the existing workflow ID, repository, timestamp, latest attempt and full_matrix checks. Compare complete tree IDs from GitHub commit records for exactly two parents and the second parent SHA. Require a same-repo Test workflow_dispatch on a branch at that SHA. Other histories or missing evidence run the matrix. No lookup by branch name after deletion.
- Only a first manual dispatch on refs/heads/main for a merge may skip the matrix by default. Allow force_full and always execute on subsequent dispatches and reruns. Manual runs cannot publish. Check no other manual target run, including during lookup. Print a link and evidence in the summary.
- A tag must still validate the latest successful manual target run. Prefer the actual exact-SHA full matrix. If that run was a verified main reuse (successful lookup, skipped matrix), independently revalidate the original full PR matrix completed before that main run. Never trust a skipped matrix by itself. A more recent failed or incomplete attempt must veto older evidence. Fail closed on errors or ambiguity. Retain the new stable tag and successful checks gates.
- Failure and rollback: on a miss show why and run all checks. Force full to bypass reuse. Revert workflow and helper together if inputs begin to depend on history.
- Prove with API fixtures and a read-only replay on real metadata. Report the four jobs avoided only on verified hits. No wall-clock speed guarantee.

The plan review identified a successful lookup job after a failed lookup step. Require a separate successful confirmation before treating a skipped matrix as reuse. Count a completed four-job matrix even after a lookup miss. Limit lookup time and reject ambiguous overlapping retries. Show the attempt and both commits in the run summary.

## Work

- [x] 1. [deep] Update tools/ci_reuse.py, .github/workflows/test.yml, tests/test_ci.py and docs. Exercise equal and unequal trees, stale runs and partial data, retries, lookup failure, forced runs, skipped and real jobs, exact SHA path and tag-only release. Verify workflow syntax and make check. Independent diff and security reviews.

## Replay

GitHub retained manual run 53128544713 after PR #12 lost its task branch. The merge and its second parent shared tree `1a7a75276eee9696f92f421ea6021e65d6e44aaa`. The previous helper accepted all four parent jobs but could not use them on main. Replaying the original Git and job records with a simulated first main dispatch and a simulated confirmation selected that same full attempt on both main and tag. Changing the tree, removing macOS or introducing a failed retry required a full matrix. A read-only lookup against the GitHub API for the 2.8.1 tag selected the successful second main attempt. These checks do not measure hosted queue time.

All 27 targeted CI tests and actionlint passed. The local suite completed with 198 passes and one Windows-only skip. Independent diff, security and external diff reviews passed. Confirm the new summary and skipped jobs on the first hosted main dispatch after merging and on the next release tag.

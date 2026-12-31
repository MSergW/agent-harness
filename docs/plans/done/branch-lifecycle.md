# Task branches and release checks

Base a2df1e1. The portable examples at 0f3ea46 add offline scripts, recipes and an attachment replay test.

1. [standard] Test both edit variants with a second name. A constant greeting passed the original probe. Confirm valid edits pass and constant names fail.
2. [standard] Trigger Test on version tag pushes and manual dispatch only. Verify the selected commit before retrying an unassigned job. Annotated tags point at tag objects, so resolve the full ref to its commit. Preserve checks for a moved branch and tag.
3. [standard] Record how to retire a merged task branch. Verify the exact tip in published main before removing that branch. Keep worktrees, unrelated branches and tags intact.

Use local checks and independent review before merging. Do not tag this change.

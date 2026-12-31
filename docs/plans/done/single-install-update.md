# One shared installation and reversible updates

Completed through step 6 with owner approval. Deep risk.
Base `539afb0b9c7859f71e8748ee859b04da660de6fe`, clean main at start, baseline make check passed (102 tests, one skipped). Harness fingerprint `3cfa767e71251ee1`.

## Decisions and evidence

- Use one physical Git checkout at `~/.local/share/agent-harness` shared by all selected clients. Leave the development repository, PATH and unrelated projects alone. No permanent archives, moving tags, background updates or added clients.
- Observed a non-Git parent with five snapshots. The active snapshot matched all 215 tracked files of v2.2.0 byte for byte. Three skill links, nine profiles and 21 hook settings files across six projects plus a worktree referenced it. Older copies and references outside the inspected roots remain unverified. Keep inventories and backups private.
- Original idea of swapping a link fails because install.py resolves absolute paths. Use a fixed real root and regenerate profiles. A blanket hook rewrite changes guard coverage. Preserve each client's existing groups and timeouts. Proof is the same link identity across normal updates and equivalent hook settings across migration.
- Reuse bin/ah.py dispatch, VERSION, core/scripts/install.py rendering, managed group detection and dry runs. Existing --force can overwrite foreign profiles and SKIP can leave partial installs. Neither is sufficient evidence of success. Reuse tools/publish_release.py stable tag rules and the tested release workflow.
- Safety contract: fail closed on ambiguity, keep a recovery command independent of the installed version, and test a failed update and recovery before touching real files. Full atomicity across multiple directories is unavailable. Use an exclusive maintenance window, durable private recovery records and verified restoration.

## Work and acceptance

- [x] 1. [standard] Resolve releases. Add core/scripts/releases.py and tests/test_releases.py. Default and literal latest resolve GitHub's published latest stable release for MSergW/agent-harness. Pin the returned exact vX.Y.Z tag once. Include the tested commit SHA in release metadata via tools/publish_release.py. Require latest to match that SHA before execution. Test a moved tag retaining VERSION and missing metadata in tests/test_publish_release.py and resolver fixtures. This assumes trusted release metadata. Accept a bare X.Y.Z for an explicit existing stable-format tag, including historical tags without a Release. State that pins bypass publication status.

  Reject malformed input, drafts or prereleases for latest, missing refs, ambiguous or moved known tags and VERSION mismatch before running target code. Fetch the exact tag from the fixed repository into a temporary ref, peel annotated tags and record the commit. No fallback to main. Retain the existing VERSION gate in tools/release_notes.py and tests/test_release_notes.py. Mock offline failures, rate limits, tag versus branch collisions and higher unpublished tags.

  Review — ah-reviewer.
- [x] 2. [deep] Bootstrap and update. Add a reusable Python entry point in tools/ for fresh installation and recovery, also callable from bin/ah.py as `ah update [latest|X.Y.Z] [--dry-run]`. Document a pinned, inspectable bootstrap from the official release, independent of the installed CLI. Test bootstrap from an empty home. Stage beside the final path, install only into an absent destination and render profiles at the final path.

  Existing snapshot trees require step 5. Journal the first install before moving anything. Inject a crash after the first link and verify recovery to an empty home followed by successful retry. Record managed root identity, selected clients, config locations, profile digests and revision privately outside the checkout. Refuse development clones, changed origins, linked roots, dirty or unexpected files, drifted profiles, mismatched links and competing operations.

  Lock before preflight. Bind subprocesses to recorded absolute paths and refuse unexpected CODEX_HOME or CLAUDE_CONFIG_DIR changes. Update client records after explicit successful installs. Test adding Claude after Codex, then updating both. Preview reports old/new versions and affected paths without persistent changes. Same commit with intact state is a no-op.

  Review — ah-reviewer and ah-security-reviewer.
- [x] 3. [deep] Exercise updates and rollback in tests/test_update.py and tests/test_coordination.py. Run the updater from an independent temporary location so replacing the checkout cannot change running code. Close active clients. Save the exact managed files and retain the original checkout as a temporary rollback directory. Journal each phase, swap in the new detached checkout and invoke its installer in a fresh process for existing clients only.

  Check version, links, generated profiles and hook compatibility. Preserve customizations. Ordinary updates leave project files untouched. Stop before incompatible hook or client changes. On any failure restore the previous commit, files, modes and state. After interruption offer explicit recovery before retry.

  After verified success and agreed cleanup retire only this transaction’s temporary checkout, backup and journal. Preserve interrupted recovery data and test bounded storage across repeated updates. Test shallow clone, offline errors, concurrent attempts, local edits, partial profile writes, crash, repeated recovery and upgrade → downgrade → upgrade. For a pin predating update (including 2.2.0), show how to return via the standalone bootstrap even if ah update disappears.

  Review — ah-reviewer and ah-security-reviewer.
- [x] 4. [standard] Document and qualify. Update README.md, README.uk.md, docs/reference.md and docs/decisions.md. Cover Bash, Git Bash and Windows PowerShell, latest, pin, preview, offline limitations, recovery, migration and hooks. Remove release-dependent paths and headings. Test snippets with local fixtures. Include a documented migration rehearsal for existing shallow version-directory installs from the previous README, preserving local work and rollback. Rehearse step 5 and step 6 with disposable homes, project worktrees, mixed hook modes and injected failure.

  Review — cross-step ah-reviewer from Base, then make check once on final code and supported OS smoke tests. Gate live use on a tested published release containing the updater. Release and deployment require separate authorization.
- [x] 5. [deep] Migrate this workstation once. Stop clients and scheduled writers before the final inventory and backup. Reinventory all known client homes, custom paths, project settings, scripts, worktrees, links and old-root references. Record ownership, modes, hashes, local changes, hook events, guard mode and timeout per client/project. Abort on unresolved ownership, conflicts or incomplete backups. Stage and verify the chosen release in a sibling temporary directory. Save a private restorable backup of settings, links and profiles and a recovery script outside both trees.

  Recheck hashes and link targets immediately before each replacement. Preserve concurrent changes for reconciliation if any drift is detected. Rename the whole old root to a same-volume backup, move the staged checkout into place and immediately restore the old name if that fails.

  While clients remain stopped, relink only confirmed old targets, regenerate managed profiles and migrate only matching hook paths using core/scripts/install.py with per-client preview and semantic comparison. Preserve unrelated JSON and custom commands. Any mismatch or failed smoke test restores the old tree and exact external files before resuming.

  Review — ah-reviewer on sanitized rehearsal evidence before cutover.
- [x] 6. [deep] Validate before cleanup. In fresh sessions verify all three clients resolve the shared skill, load profiles and report the chosen version. Check each recorded hook from its project including the worktree, guard presence/absence, custom settings and project status. Compare counts to inventory, rescan old paths, check the development checkout is unchanged and repeat update preview.

  Keep the backup until all checks pass. Present exact deletion candidates and unique files for explicit approval. Delete only verified obsolete snapshots and temporary backups within the recorded backup location, never follow links, never glob the active root. Preserve unknown data and retain recovery instructions. Verify one real installation, no dangling references in audited locations and no copies added to projects.

  Review — ah-reviewer on redacted results before deletion.

## Review record

Four independent lenses and one judge accepted seven distinct risks from eight findings. Step 1 covers moved release tags. Step 2 covers redirected homes, interrupted bootstrap and added clients. Step 3 covers backup retention. Step 4 covers prior README installs. Step 5 covers concurrent edits. No unresolved design objections. Implementation through step 4 is in commit `2bd6474`. Release and migration verified. Harness fingerprint after implementation `cf734a7e01024843` reflects changes to the launcher, scripts and tools. Project rules and feature settings were unchanged.

- Step 1 verified release selection, moved tags and incomplete assets against offline fixtures. Checked sparse publication with a local stand-in for the GitHub CLI.
- Step 2 verified the packaged installer, dry runs, adding clients and profile drift in disposable homes.
- Step 3 exercised interrupted installs, recovery and late directory changes. Tested all three local release tags from 2.2.0 through 2.0.0 on macOS and returned to a synthetic candidate using the archive.
- Step 4 passed independent code and security rechecks and make check (136 tests, 135 passed, one Windows-only skip). README commands ran in Bash and PowerShell 7 on macOS using local fixtures. Rehearsed the legacy migration, interruption and retry with a disposable worktree.
- Branch CI and tag CI passed Linux, Windows and macOS. Published v2.3.0 at 1275fdd. Verified the uploaded archive digest and tested the pinned release in a disposable home.
- Step 5 completed after an isolated rehearsal and independent review. The development coordinator used no installed hooks. The staged installation passed all client and hook checks. Preserved settings, modes and Git statuses.
- Step 6 verified all three skill paths and profile sets in fresh client processes, 21 SessionStart responses and nine guard denials. Retired five old snapshots after comparing all 1,066 files with their Git objects. Kept only private settings backups and recovery instructions. Final update preview reported 2.3.0 already installed.
- Finder metadata could invalidate the checkout fingerprint in 2.3.0 despite .gitignore. The [2.3.1 patch](patch-2.3.1.md) resolved this for ordinary untracked .DS_Store files. A subsequent ah update to 2.3.2 preserved client links and project settings.

## Implementation decisions

A staged, detached checkout at the same final path replaces an in-place switch. Keeping the original tree until verification also preserves its Git state on rollback. External skill links keep their identity. Run from outside the installation. Package the recovery CLI as a standalone Python archive attached to the tested release so an older target cannot remove the recovery tool. The development checkout remains independent.

## Open boundaries

No automatic discovery can prove all external references are absent. Agree inventory coverage and any exceptions before cutover. A requested older release may require an explicit compatibility warning. If a safe downgrade cannot preserve client state, stop with the current installation intact. No project-wide guard changes or automatic cleanup.

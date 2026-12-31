---
name: handoff
description: End-of-session checkpoint — update PROGRESS.md, docs/decisions.md, docs/plans/tech-debt.md, and docs/plans/review-misses.md so any next session resumes cleanly.
---

# Handoff

Goal: the next session starts from concise project files, never from re-reading a long chat transcript.
Write project files in the project's established language. Respect read-only/`inspect` requests (if the owner asked only to inspect, output the summary in chat without editing files).

## 1. Record honest verification state

Note the latest commit (`git rev-parse --short HEAD`) and uncommitted files (`git status --short`). For an interruption, use the plan or `PROGRESS.md` to record the step, worker state, files, latest check attempt and result, review round, unresolved example and next action. Link existing results with enough input and scope detail to apply the [reuse rule](../verify/SKILL.md#reuse-current-evidence) on resume. Include incomplete attempts and unchecked requirements.

## 2. Update project memory files (only those present or needed)

1. **`PROGRESS.md`** (keep concise and `< 40 KB`; replace stale status rather than appending an endless diary):
   - **In progress:** active plan/file, unfinished step, last check, review round if any, worker state and any unresolved review finding.
   - **Next:** 1–3 concrete next actions + any `NOT CHECKED` live verification items.
   - **Current state:** date, short SHA, check result, what was completed, and separate facts for *committed locally vs pushed vs deployed vs verified live*.
   - **Open questions:** decisions waiting on the owner.
   *(Archive older completed items beyond the latest 5 into `docs/progress/<YYYY>-W<WW>.md` if the repo uses weekly archives.)*
2. **Active plan in `docs/plans/`:** tick `[x]` completed steps with 1–2 lines of evidence (commit SHA + check/review verdict). Move fully completed plans to `docs/plans/done/` when all steps and acceptance checks are done.
3. **`docs/decisions.md`:** record non-obvious architectural/product decisions made by the owner in this session (and explicit owner rejections as `## YYYY-MM-DD — Rejected: <topic>` so future sessions don't re-propose them).
4. **`docs/plans/tech-debt.md`:** add one-line entries for deferred `[note]` review items, pre-existing defects, or deliberate shortcuts. For defect debt, record or link to the reproduction conditions, expected result and comparable before/after observations when available. Mark unreproduced defects as open and state what evidence is missing. Use [verify](../verify/SKILL.md) to check a claimed fix or the stated completion criterion for non-defect work.
5. **`docs/plans/review-misses.md`:** if the owner caught a bug after `ah-reviewer` said `OK`, record what slipped through and why. If it generalizes into a reusable cross-project lesson (no project names, paths, or secrets, `<= 2048` bytes), check for duplicates via `"<AH_ROOT>/bin/ah" memory search`, then show the draft card to the owner for `specialists/<role>/memory/lessons/<slug>.md` before saving.

## 3. Final reply (3–5 lines)

Use the configured reply language to report what was done, exact verification/git status, and the immediate next step. Apply git-commit §1 to handoff changes.

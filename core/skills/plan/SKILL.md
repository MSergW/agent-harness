---
name: plan
description: Frame, critique, execute or resume an agreed plan with fresh workers, targeted checks and observable acceptance.
---

# From idea to acceptance

Use for multi-step changes and decisions about data, rights or contracts. For a known local fix go straight to implementation and verify. Stop at the plan when only drafting was requested.

## Frame the outcome

Run `depth` first (idea → idea_attack → revised idea before plan → plan_attack) and read the project plan overlay (plan.md). If depth shows the goal is met, stop with proof. Group known owner choices before drafting if the premise is open, otherwise at the draft. Always show the drafted steps with numbers, tiers, status and review assignments (including light steps). Update at milestones. Preserve full critic reports where the project requests them.

Reuse depth evidence and decisions. Check local conventions in .harness/skills/. A past decision gives context, never permission.

Use the project template or write docs/plans/<topic>.md in the project language:
- Goal and exclusions. Quote ambiguous requirements beside your interpretation. Mark unconfirmed assumptions.
- Record the four depth answers once.
- Decisions with evidence, open choices and rollback for risky writes. If critique materially changes a decision, capture the original choice → counterexample → revision → proof in one line. Acceptance covers starting role/state → action → visible result, including failures.
- Ordered testable steps with files and checks. Example: `- [ ] 1. [deep] Preserve rows in db.py. Upgrade an old fixture twice in tests/test_upgrade.py and compare values and counts. Review: ah-reviewer before commit.`

## Challenge assumptions

Use standard depth by default, [light] for mechanical work, [deep] for migrations, money, permissions, secrets, external contracts or major architecture. Add a browser scenario for [ui]. Honor agreed [browser], [security], [critic], [second-review], [full-check] and [parallel] markers.

Apply `plan_attack` per entry. Without a setting, critique standard and deep plans, light only on request. Classify overall risk separately from individual steps. A deep step makes the plan deep.
- Light on request or standard: one fresh `ah-plan-critic` in **plan** mode covering relevant lenses.
- Deep: launch four independent **plan** critics in parallel on the same plan, one each for data, ops, users and security. Queue separately if capacity is limited. Then give a fresh `ah-plan-critic` in **judge** mode the goal, plan and complete labelled reports. Announce five runs. Report missing lenses on interruption. Use the same judge for conflicting independent opinions.
- Judge returns ACCEPT (fix or missing check), OWNER (options and recommendation), REJECT (contrary evidence) with source numbers. No new findings. Show the owner totals and the highest-impact risk.
- For contested designs seek independent views with the same brief. Apply `outside` for external plan-review only when agreed (see entry/SKILL.md). Merge duplicates and test the strongest counterexample against code.
- If `second_opinion` is enabled and may apply, ask for consent once in the decision round: provider, steps, material, transport and tools (CLI temporary diff access, separate approval for `--full-project` including parallel edits, API text only), charges and attempt limit. Record the answer. A new session confirms approval once.
- Judge risk separately from remedy cost. Keep fixes aligned with the goal. Put proven fixes or probes for plausible risks in the earliest affected step. Explain dismissals. Record a confirmed CARD_HIT once via `"<AH_ROOT>/bin/ah" hit plan-critic <id>`.
- Group remaining owner choices per core/AGENTS.md §2 and preserve answers in Decisions. Present one consolidated decision round before autonomous implementation. Proceed on an already approved scope without asking twice. Leave optional additions out without approval.

## Execute or resume

After applying critique and owner choices, the coordinator maps each original acceptance criterion to a specific step, starting role and state, action and observable outcome. For a redirected failure, name the screen, control or log and who can see it. Resolve gaps and contradictions while preserving the original goals. Return material changes to the owner and hold affected work until they are decided. Repeat the check after revisions and before executing affected work.

Before creating a worktree check `git status --short -- AGENTS.md REVIEW.md CLAUDE.md GEMINI.md .harness .agents/skills` and compare the intended base. Warn about uncommitted rules or differing versions. Pass the correct rules location to every worker and reviewer or use the existing checkout. Never copy secrets or commit unrelated rules to make a worktree pass.

Record the Agent Harness fingerprint from `"<AH_ROOT>/bin/ah" route` at planning. Compare before each step and on resume. If changed, report it and keep the original release when available, otherwise reconcile affected instructions and checks.

On the agreed branch record Base (starting SHA or unborn), dirty paths and baseline failures once. Keep before-copies of overlapping changes as needed. For an interruption record one line in the plan or PROGRESS.md with step, worker status, files, last check, review round, unresolved example and next action. On resume keep Base, check for active workers, reconcile files, commits and checks and continue at the first unmet outcome. Preserve partial work.

Use `"<AH_ROOT>/bin/ah" route <claude|codex|agy> <light|standard|deep>` per step. Keep model names out of plans. In Claude pass model=sonnet for light/standard, opus for deep by default. In Codex verify available models and effort before a fresh spawn. In Antigravity use the selected model if supported. When inheritance is unavoidable disclose it before work. Do not silently upgrade or replace a worker. For a locally executed light edit state the coordinator model and reason. Follow entry's progress reporting.

Do the requested step or run the requested sequence without routine pauses. Run steps in order. Only independent steps with disjoint files that the plan marks [parallel] may overlap. During overlap workers edit only declared files and report other affected docs, the coordinator alone edits shared documents and stages, nobody uses stash, checkout, restore or reset, and baseline probes run in a disposable copy. Tell reviewers which paths belong to other steps. Repeat checks whose inputs changed.

Give each step to a fresh worker when available with root, plan, step, files, rules and expected evidence. Workers leave edits uncommitted. Disclose local fallback.

1. Reproduce first when possible. Before editing, search by behavior and standard operations. Read matching definitions and tests. When imports change, exercise supported launch paths. For waits or dialogs, test what started earlier and could finish while waiting. For filters compare allowed and rejected examples before and after. Explain differences. Search docs for changed behavior and names. Update those this step makes false or incomplete. List older drift separately. Return paths, entry points exercised, reused helpers, docs checked, evidence and doubts.
2. Run targeted checks. For a disputed pre-existing issue, try the same probe on the step baseline and the change under identical conditions. Leave origin open if unverified. Resolve doubts before review and pass open questions without suggested answers. Follow verify §§2–3 for substantive changes and live checks. After three blocked rounds leave the step open with a concrete example. A quota interruption is a checkpoint.
3. Obtain reviewer OK before a step commit, including a mechanical step. Tick with evidence. Follow core/AGENTS.md §5 and git-commit for commit authority. Pause for destructive actions, owner decisions or genuine blockers.

## Close the plan

Have a fresh ah-reviewer check interactions across substantive steps from Base, including committed, staged, unstaged and new files. Reuse an independent review covering the same final change if relevant contracts still match, including after rebase. Reopen only affected steps.

Compare each decision and criterion with evidence via verify §4. When applicable, finish independent acceptance on observations before the one full check. After a fix repeat affected observations and reviews, then run the full check on the final state.

Use the aggregate project check result from verify §1. `FAIL` and `BLOCKED` keep the plan open and prevent opening its PR. `PASS_WITH_GAPS` permits closure and PR creation under this check when every gap is disclosed. Review, acceptance and Git rules still apply. Use handoff when useful and archive only completed plans.

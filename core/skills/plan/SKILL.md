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

For a performance claim, record the target metric and threshold, representative workload, baseline, matched conditions, comparison rule and stopping rule before measuring. State how many trials to run and what counts as a pass, failure or inconclusive result. Name the user-visible outcomes that must be preserved and use only owner-approved tolerances for loss. See [verify §4](../verify/SKILL.md#4-result-against-the-owners-words).

Keep the local run report current without being asked. Run `"<AH_ROOT>/bin/ah" report PLAN` when the plan is recorded and when a step is ticked. Add `--final` at closure. Later PR feedback reopens the draft until you close it again. Write under its headings as events happen, from observations only, in the reply language. Mark anything without evidence unknown. Leave out secrets, customer data and raw logs. If saving fails, follow the printed advice.

## Challenge assumptions

Use standard depth by default, [light] for mechanical work, [deep] for migrations, money, permissions, secrets, external contracts or major architecture. Add a browser scenario for [ui]. Honor agreed [browser], [security], [critic], [second-review], [full-check] and [parallel] markers.

Apply `plan_attack` per entry. Without a setting, critique standard and deep plans, light only on request. Classify overall risk separately from individual steps. A deep step makes the plan deep.
- Light on request or standard: one fresh `ah-plan-critic` in **plan** mode covering relevant lenses.
- Deep: launch four independent **plan** critics in parallel on the same plan, one each for data, ops, users and security. Queue separately if capacity is limited. Then give a fresh `ah-plan-critic` in **judge** mode the goal, plan and complete labelled reports. Announce five runs. Report missing lenses on interruption. Use the same judge for conflicting independent opinions.
- Judge returns ACCEPT (fix or missing check), OWNER (options and recommendation), REJECT (contrary evidence) with source numbers. No new findings. Show the owner totals and the highest-impact risk.
- For contested designs seek independent views with the same brief. Apply `outside` for external plan-review only when agreed (see entry/SKILL.md). Merge duplicates and test the strongest counterexample against code.
- Offer `second_opinion` alongside plan confirmation when requested or enabled and potentially applicable (deep changes, data, access, money or concurrency risks). **Even one concurrency test qualifies despite any `outside` exemption.** Seek consent once for provider, steps, material, transport and tools (CLI temporary diff access, separate approval for `--full-project` including parallel edits, API text only), charges and attempt limit. Reconfirm granted consent once per new session.
- Judge risk separately from remedy cost. Keep fixes aligned with the goal. Put proven fixes or probes for plausible risks in the earliest affected step. Explain dismissals. Record a confirmed CARD_HIT once via `"<AH_ROOT>/bin/ah" hit plan-critic <id>`.
- Group owner choices before implementation per core/AGENTS.md §2. Record answers in Decisions. Proceed on unchanged approved scope without asking again. Exclude unapproved extras.

## Execute or resume

After applying critique and owner choices, the coordinator maps each original acceptance criterion to a specific step, starting role and state, action and observable outcome. For a redirected failure, name the screen, control or log and who can see it. Resolve gaps and contradictions while preserving the original goals. Return material changes to the owner and hold affected work until they are decided. Repeat the check after revisions and before executing affected work.

Before creating a worktree check `git status --short -- AGENTS.md REVIEW.md CLAUDE.md GEMINI.md .harness .agents/skills` and compare the intended base. Warn about uncommitted rules or differing versions. Pass the correct rules location to every worker and reviewer or use the existing checkout. Never copy secrets or commit unrelated rules to make a worktree pass.

Record the Agent Harness fingerprint from `"<AH_ROOT>/bin/ah" route` at planning. Compare before each step and on resume. If changed, report it and keep the original release when available, otherwise reconcile affected instructions and checks.

On the agreed branch record Base (starting SHA or unborn), dirty paths and baseline failures once. Keep before-copies of overlapping changes as needed. On interruption use [handoff §1](../handoff/SKILL.md#1-record-honest-verification-state). On resume keep Base, check for active workers, reconcile files and commits, and [reuse current evidence](../verify/SKILL.md#reuse-current-evidence). Preserve partial work and continue at the first unmet outcome.

Run `"<AH_ROOT>/bin/ah" route <claude|codex|agy> <light|standard|deep>` per step. Omit model names from plans. Claude defaults to model=sonnet (light/standard), opus (deep). For [Claude coordination](../../../docs/reference.md#automatic-step-preparation), follow SessionStart to prepare assignments, use exact generated calls and verify results before finishing. Codex requires model and effort availability checks before fresh spawns. Antigravity uses supported selections. Disclose unavoidable inheritance beforehand. Never silently upgrade or replace workers.

**Before delegating or editing each planned step**, verify approved scope and required project confirmation even under autonomy. Check that you actually made each due offer (`outside`, manual `plan_attack`, applicable `second_opinion`). Stop for missing prerequisites. Cite sources, group omitted offers with open questions and await a reply. For offers unanswered at plan approval, record “not sent (unanswered)” once in Decisions. Continue authorized local work without asking again. Silence never waives required checks.

**Before starting the worker**, announce the assignment in your own words. “Step [ID], [scope] approved by [basis]. [Applicable external decisions]. [Count] [role] using [requested model and effort] will [purpose].” Before direct edits replace the assignment with coordinator model and reason. Correct omissions before acting. Proceed without waiting. Notices grant no authority.

Do the requested step or run the requested sequence without routine pauses. Run steps in order. Only independent steps with disjoint files that the plan marks [parallel] may overlap. During overlap workers edit only declared files and report other affected docs, the coordinator alone edits shared documents and stages, nobody uses stash, checkout, restore or reset, and baseline probes run in a disposable copy. Tell reviewers which paths belong to other steps.

Give each step to a fresh worker when available with root, plan, step, files, rules and expected evidence. Workers leave edits uncommitted. Disclose local fallback.

1. Reproduce first when possible. Before editing, search by behavior and standard operations. Read matching definitions and tests. When imports change, exercise supported launch paths. For waits or dialogs, test what started earlier and could finish while waiting. For filters compare allowed and rejected examples before and after. Explain differences. Search docs for changed behavior and names. Update those this step makes false or incomplete. List older drift separately. Return paths, entry points exercised, reused helpers, docs checked, evidence and doubts.
2. Run targeted checks. For a disputed pre-existing issue, try the same probe on the step baseline and the change under identical conditions. Leave origin open if unverified. Resolve doubts before review and pass open questions without suggested answers. Follow verify §§2–3 for substantive changes and live checks. After three blocked rounds leave the step open with a concrete example. A quota interruption is a checkpoint.
3. Obtain reviewer OK before a step commit, including a mechanical step. Tick with evidence. Follow core/AGENTS.md §5 and git-commit for commit authority. Pause for destructive actions, owner decisions or genuine blockers.

## Close the plan

Ensure an independent ah-reviewer review covers interactions across substantive steps from Base, including committed, staged, unstaged and new files. Use a fresh reviewer when [existing review evidence](../verify/SKILL.md#reuse-current-evidence) leaves a gap. Reopen only affected steps.

Compare each decision and criterion with evidence via verify §4, including applicable independent acceptance. Satisfy the final full check in verify §1.

Use the aggregate project check result from verify §1. `FAIL` and `BLOCKED` keep the plan open and prevent opening its PR. `PASS_WITH_GAPS` permits closure and PR creation under this check when every gap is disclosed. Review, acceptance and Git rules still apply. Use handoff when useful and archive only completed plans.

In the final response after the last action, including PR creation or update, disclose any missed, incomplete or late notices. Report unknown emission separately. Preserve earlier omissions after recovery. Never repeat actions to repair notices.

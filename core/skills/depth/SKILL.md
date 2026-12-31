---
name: depth
description: Frame an idea before a plan or cross-module change. Expose decisions and test the premise before implementation.
---

# Depth

Skip for a known local fix. For a light plan give the goal and its proof in one line. Otherwise read the project `.harness/skills/depth.md` when present. Before the first question or plan, trace current behavior through code and tests. Search related modules, configuration, installed dependencies and relevant decisions, progress and completed plans for answers. Distinguish observed behavior from product intent. If the goal already holds, show evidence and stop. Otherwise show the smallest outcome and four brief answers:

1. What would a top specialist add beyond the request? Consider empty, denied, retry, concurrency, migration and cleanup. Offer at most four useful proposals, strongest first. Label each **project rule** (cite it and include it) or **optional** (owner decides). Reopen a rejected choice only with new evidence, naming the earlier rejection and the change.
2. Which real input, trace, sanitized sample or schema did you check? State any missing evidence.
3. What can we reuse, simplify or remove? Cite the closest match (path or symbol), its fit or mismatch and the missing behavior. Flag gaps in the search. Measure a baseline before optimizing.
4. What observable result beyond normal checks will prove it? Include a failure case.

Restate the goal, starting evidence, method and proof in one paragraph. Preserve scope. Use the configured reply language for this summary.

## Idea before plan

Capture the idea in chat or the project's idea file: original problem, who is affected, constraints, what already works, what to reuse and the smallest remaining change. No step list yet.

For an uncertain premise or deep change, apply `idea_attack` from the entry before drafting. Give one fresh `ah-plan-critic` in **idea** mode the owner's words, constraints and evidence locations without your proposed solution or arguments. Check counterexamples against real code. Carry valid risks into the plan. Group open choices per plan/SKILL.md. Apply idea_attack also to new product choices, even if implementation looks simple. With no setting, use it for uncertain or deep ideas and on request. An explicit idea critique uses **idea** mode directly.

Show the delta before planning: **original idea → counterexample → revised idea**, what was retained, what was rejected with evidence, and choices still open. Keep the original next to the revision. A valid outcome is to simplify, reuse something or drop the idea. If the owner accepts a changed premise, plan from that version. A plan critique cannot substitute for this pass. Reuse an existing idea review if its assumptions still hold. For an idea-only request stop after this summary.

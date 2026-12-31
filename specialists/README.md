# Choosing a specialist

Ask for a **profile** by its installed name in a fresh client session. Use the **memory role** with `ah cards` to read the same checks yourself. The installer generates three read-only profiles from [core/agents](../core/agents/). The four role directories hold a method (`ROLE.md`) and 140 active cards.

| Task | Profile or procedure | Memory role | Cards |
| --- | --- | --- | ---: |
| Challenge an idea, review a plan or judge reports | [ah-plan-critic](../core/agents/plan-critic.md) | [plan-critic](plan-critic/) | 34 |
| Review a change, audit a module or check acceptance | [ah-reviewer](../core/agents/reviewer.md) | [reviewer](reviewer/) | 65 |
| Trace access and data boundaries or verify findings | [ah-security-reviewer](../core/agents/security-reviewer.md) | [security-reviewer](security-reviewer/) | 18 |
| Observe a web flow, sweep a section or audit by user role | [verify §3](../core/skills/verify/SKILL.md) with a browser | [ui-reviewer](ui-reviewer/) | 23 |

## Brief a fresh reviewer

Give the specialist the original goal, mode, scope and relevant decisions. Keep the implementer's conclusions out of the brief. Identify unrelated changes and any limits on what the reviewer may observe. The coordinator handles fixes and Git. If independent review is unavailable, say so and identify which checks you ran yourself.

The following prompts use a fictional booking service. Substitute your own paths and observations.

### Before implementation

> Ask ah-plan-critic in plan mode to check docs/plans/booking.md through the data and ops lenses. One seat remains and two requests arrive together. Can the proposed sequence uphold the limit? Cite the earliest affected step and the code behind your answer.

For **idea** mode, supply the original problem and ask whether an existing mechanism already solves it. Both idea and plan reviews start with a premise check. Choose any of `data`, `ops`, `users` and `security`, or leave the choice open for all four. In **judge** mode supply the reports to reconcile. Expect accepted findings, owner decisions and rejected findings with source references.

### During code review

> Ask ah-reviewer for a diff review against HEAD in src/bookings/ and tests/bookings/. Include the new untracked retry test. A retried reservation must consume one seat. Trace the write and return a verdict with evidence for each finding.

For a **module audit**, name the whole module, even with a clean diff. Ask for triggers, effects, coverage and unknowns. Add **intent** and supply the requirements to map each promise to code. Runtime behavior remains unverified in this static comparison.

> Ask ah-security-reviewer to review the booking module. Only organizers may restore cancelled bookings. Trace the current and history routes and list the permission checks with file and line references.

Use a security **diff** or **module** review for a verdict. For **audit verification**, supply the original claims and ask which are confirmed, need validation or are rejected. The [history restore card](security-reviewer/memory/lessons/history-restore-as-write-path.md) explains why a restore deserves the same scrutiny as any other write.

### At the browser and at acceptance

> Use verify §3 in a disposable preview as an organizer. From Bookings, reserve the last seat, reload and read the remaining count. Check the dialog at 1024 px and report any clipped controls.

Use **verify** for one flow, **sweep** for a section or **audit** for everyday tasks by role. Load the corresponding UI cards first. For a sweep, the [intermediate width card](ui-reviewer/memory/lessons/middle-widths-break-first.md) adds 700, 800 and 900 px to catch clipping between desktop and mobile layouts. Record the observed state and any inaccessible steps.

> Ask a fresh ah-reviewer in acceptance mode to check two criteria. The reservation must survive reload and a viewer must be unable to reserve. The organizer saw one seat, reserved it and saw zero after reload with the booking listed. No viewer account was available.

Expect **PASS** for persistence and **NOT CHECKED** for the viewer restriction. A contrary observation warrants **FAIL**. Supply only authorized, sanitized observations and ask for evidence per criterion.

## Add a project checklist

Put project-specific checks in `.harness/specialists/`. Choose the filename by assignment.

| Assignment | Filename |
| --- | --- |
| Idea, plan or judge | `plan-critic.md` |
| Diff, module audit including intent, acceptance | `reviewer.md`, `code-auditor.md`, `acceptance.md` respectively |
| Security | `security-reviewer.md` (falls back to `security-auditor.md`) |
| UI verify, sweep, audit | `ui-verifier.md`, `ui-sweeper.md`, `ui-auditor.md` respectively |

For example, in `acceptance.md` ask for the remaining count after reload and the viewer's observed result. Include the starting state and the evidence needed to decide. For a check that applies across projects, see [specialist memory](../docs/specialist-memory.md).

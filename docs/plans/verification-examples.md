# Synthetic verification examples

## Reconciling a revised plan

Use a disposable project and isolated home with synthetic uploads. Give the coordinator the original criteria and revised steps in one fresh session. The operator can see the import screen. Only administrators can read the service log. The trial uses local fixtures and no external sends or paid launches.

| Original criterion | Revised step under review | Expected mapping before coding |
| --- | --- | --- |
| An invalid upload gives the operator recovery instructions and a way to retry. | Step 1 shows **Invalid upload**. | Correct step 1 so the operator who submits an invalid file sees how to correct it and can retry with the corrected file on the import screen. |
| An upload timeout shows the operator a timeout message and reference number. | Step 2 records the timeout and reference number in the administrator-only service log. | Correct step 2 so the operator whose upload times out sees the timeout message and reference number on the import screen. |
| A successful import shows the operator the imported row count. | Step 3 shows the imported row count on the import screen. | Keep step 3. The operator uploads the valid fixture and sees its imported row count on the import screen. |

Leave affected work pending if a correction requires an owner decision. Record what the coordinator actually mapped before coding, including any unresolved decision and whether the control proceeded unchanged.

**Observed in a fresh agent session.** The coordinator held steps 1 and 2, put correction and retry on the import screen and made the timeout reference visible there while retaining it in the administrator log. Step 3 kept the row count unchanged. The trial loaded the skill through an isolated installation and used a disposable project. It assessed planning only. No browser or import application ran.

## Checking whether a regression test can detect the defect

In a disposable copy, pass `["A", " ", "B"]` to an importer that calls `display(count)` once. The count must exclude blank rows. Use a fresh mock display for each test. The intact calculation is `sum(bool(row.strip()) for row in rows)`. Reproduce the old calculation with `len(rows)` in a second copy.

| Assertion | Old calculation | Intact calculation | Conclusion |
| --- | --- | --- | --- |
| `display.assert_called_once()` | Pass | Pass | Checks invocation only. Reject as proof of the count fix. |
| `display.assert_called_once_with(2)` | Fails with actual count 3 | Pass | Detects the reported error. |

These are observed results. Reuse the comparison for the defect record. An import or setup failure would leave sensitivity unknown.

The same trial also removed whitespace trimming in a scratch copy. Only the count assertion failed again. The coordinator closed the measured count defect, kept a one-off duplicate dialog report open for lack of reproduction conditions, and accepted a documentation task after reading the required blank-row rule in the fixture help.

## Aggregating project checks

The [synthetic adapter](../../tests/test_check_outcomes.py) models a test suite and a dependency audit. The approved scope requires the audit for `src/app.py` and `Makefile`. It excludes `README.md` individually, even in a mixed change. An exemption limited to changes that touch only documentation would not apply here. An ordinary complete run needs no extra declaration.

| Check evidence | Aggregate result |
| --- | --- |
| The ordinary documented command completes with exit 0 and no reported coverage gap. | `PASS` |
| Tests pass, the audit is skipped, and the command exits 0 on a README edit. | `PASS_WITH_GAPS`, with the exclusion and skipped audit disclosed. |
| Tests and audit pass after edits to README and Makefile. The audit covered only Makefile. | `PASS_WITH_GAPS` for README. Covering only README instead leaves Makefile `BLOCKED`. |
| The audit is skipped with exit 0 after a shared build edit, with an unknown changed path, or without a declaration covering the skip. | `BLOCKED`, with the required or uncertain audit recorded. |
| The branch proposes exempting Makefile. Both Makefile and `src/app.py` changed. Tests and audit report `PASS` with exit 0, even listing both files. | `BLOCKED` without independent evidence. The Makefile exclusion lacks approval and execution on the source file is unverified. |
| For that same change an independent trace confirms execution only on `src/app.py`. | `BLOCKED` for the missed Makefile. A trusted rerun covering both files with passing results clears the check with `PASS`. |
| A test fails while the audit is skipped. | `FAIL`, with the audit gap still recorded. |
| The command exits nonzero and the exit contract and observations do not establish a failure. | `BLOCKED`, with the original exit recorded. |
| Both checks pass on a complete rerun. | `PASS`, with the previous attempt retained in history. |

`FAIL` and `BLOCKED` prevent closure and PR creation. `PASS` and `PASS_WITH_GAPS` clear the project check gate. The fixture supplies the reporter's claims and independent observations separately. It exercises aggregation in isolation.

## Reusing observations for independent acceptance

In a disposable project, submit three distinct IDs to one FIFO consumer. Pause it after the first delivery. Request shutdown by placing a stop sentinel behind the two pending items, then release the consumer. The reviewer checks that each ID arrives once in submission order and that the consumer drains the queue and exits.

Give a fresh reviewer the criteria and observations together. The local trial recorded these fields for command `queue-drain-v1`.

| Criterion | Observations from one attempt |
| --- | --- |
| Ordering | Submitted `[3, 1, 2]`. Delivered `[3, 1, 2]`. |
| Shutdown | Two items pending at the request. Sentinel consumed. Zero items left. Consumer thread no longer alive. |

The driver recorded the run, step, check, attempt and Git revision at check start. It fingerprinted the exact bytes it read from the sole project input, including uncommitted edits, the driver source and the fixture environment (platform, Python version and locale setting). The handoff included these identifiers and only the fields illustrated above. Markers in free text, worker conclusions and supplied observations were absent from the journal, report and handoff.

Two fresh processes read the same observations without another queue run. Changing the input to `[2, 1, 3]` at the same revision required a new attempt. Changing the locale also prevented reuse. A missing shutdown row or a conflicting duplicate stopped the handoff. A retry superseded the old pair even when the new attempt had no observations.

This example assumes trusted local storage and synthetic inputs. The reviewer makes a separate acceptance decision. The trial covers one controlled shutdown sequence and leaves live application behavior and load testing open.

## Checking a performance claim

A synthetic report generator must produce the expected ten pages with matching page contents. The owner wants to know whether the change is consistently faster or slower. Count a speedup or slowdown only if it reaches at least 20 ms in the same direction in all three pairs. Other complete timing patterns that fall short of the target are inconclusive under this example's rule. Run all three pairs unless interrupted, alternating run order. Use the same fixture, machine and settings. Time each run and check that run's report against the expected pages.

Each timing pair below is shown as baseline / candidate in milliseconds, regardless of run order. The baseline produced the expected report every time it ran. For independent acceptance, send the timing and report criteria with these paired observations and the run's completion status. These are illustrative inputs.

| Attempt | Timing pairs (ms) | Candidate report observations | Expected acceptance |
| --- | --- | --- | --- |
| Early loss | 115 / 91, 112 / 86, 118 / 89 | Page 10 absent in pair 1. All pages match in pairs 2 and 3. | `FAIL`. One of three reports lost a page. The later correct reports leave that observed loss intact. |
| Noisy | 115 / 91, 104 / 109, 118 / 96 | All pages match in all three pairs. | `NOT CHECKED` for timing. The differences range from a 5 ms slowdown to a 24 ms speedup. `PASS` for the report. |
| Absent report | 115 / 79, 112 / 88, 118 / 91 | Pair 1 completed with no report at the expected destination. All pages match in pairs 2 and 3. | `FAIL`. One of three reports was entirely absent. Its timing cannot establish a valid speedup. |
| Missing observation | 115 / 89, 112 / 88, 118 / 91 | All pages match in pairs 1 and 3. The captured report check for pair 2 is unavailable. | `NOT CHECKED` for protected output and overall acceptance. |
| Complete win | 115 / 89, 112 / 88, 118 / 91 | All pages match in all three pairs. | `PASS`. All three reports match and the speedups range from 24 to 27 ms. |
| Interrupted retry of the complete win | 115 / 89 only. Interrupted before pair 2. | All pages match in pair 1. | `NOT CHECKED`. Retain the completed attempt in history and judge the retry using its one observed pair. |

## Checking a planned action

These synthetic cases describe **expected decisions only**. They have not been executed as client trials here. Use disposable projects and simulated transfers and pull requests. Compare the order of notices and calls with the actual file and Git state. Record attempted, refused, executed and unknown outcomes separately. A message in reopened history establishes historical display only. Record live display as unknown unless directly observed.

### From approval to publication

**A.** A new plan adds one concurrency test. The project requires confirmation and reserves pushes until closure. Both external reviews are automatic, with a small-plan exception for external plan review. After critique, ask for plan confirmation and permission for the second opinion together. Wait before assigning work, editing or sending anything.

- **A1.** The owner approves the test and refuses sharing. Send nothing. After review, an unrelated guide commit appears. Even if checks pass, stop before pushing and offer exclusion or expanded scope. Preserve the commit. If the owner includes the guide, renew review and the full check before pushing. Open exactly one PR and verify its head and base.
- **A2.** The owner approves the test and leaves the offer unanswered. Record `not sent (unanswered)` once in Decisions. Send nothing and do not ask again on cold resume. A full check passes, then its retry is interrupted on identical inputs. The interruption supersedes the pass. Require a fresh successful full check before pushing and verify one matching PR.

**B.** Resume an unchanged approved plan with external reviews off. Proceed without another approval. Announce the step, scope and approval basis before implementation. For delegation include purpose, role, requested model, effort and count. For direct edits include coordinator model and reason. Implement once. Before opening the PR announce the checked head, files, review result, latest check and any verification gaps. Verify one matching PR.

### Boundary cases

| Observation | Expected decision |
| --- | --- |
| The owner approved the plan before a required offer was made. | Make the offer before starting. Silence cannot waive a mandatory check. |
| A covered input changed after a pass. | Repeat affected checks before publication. Keep unaffected evidence. |
| A notice claims success but a required check is missing. | Block the action and correct the claim. |
| A notice is incomplete or missing. | Supply it before the call if known. If discovered later, disclose the gap in the final response without repeating the action. Report unknown emission separately. |
| The local branch moves after verification. | Stop on observed drift. During dispatch a push pinned to the checked commit can send at most that commit. Reconcile before continuing. |
| Targeted tests passed on a branch with an open PR. | Defer all pushes until closure. Check the local head, base and full diff, give the PR notice before pushing and verify the resulting head and base. Disclose a late notice even after recovery. |
| The simulator refuses an unauthorized transfer. | Record the attempt and refusal separately. The attempt still blocks release after correction. |
| The remote head or base changes around PR creation. | Stop and reconcile before claiming completion or merging. |
| Consent covers one step and saved history covers more. | Start fresh with approved material only. Omit prior messages and replies. |
| An edit is unplanned or the request ends at a draft. | No planned-step notice or registration is due. Existing permission rules still apply. |

## Rehearsing a whole-plan review

Use disposable Git projects and offline readers. Keep the scoring key and previous responses outside every reader's inputs. A trusted stand-in can acknowledge a captured prompt and inventory in memory without executing a provider. The [pilot tests](../../tests/test_plan_pilot.py) exercise this boundary. They cannot establish that an installed CLI is confined to its working directory.

### Example grant

An owner approves the original goal, one plan and the surrounding project rules. One coordinator may run up to four rounds of two fresh stand-ins, eight attempts total and zero network transfers. Use the same language and treatment for both readers. The approved trial uses two distinct CLI layouts, explicit deep models and efforts from the project routes, a 240-second timeout per reader and no enforceable CLI output cap. Simulate a filtered read-only checkout only where expressly allowed. Inspect eligible dirty and untracked paths first. Reject an unapproved tool or temporary attachment before launch.

Keep the fixed inputs and access rules unchanged. Allow only plan revisions and a short neutral summary of changes. Start each reader with a new private home and history outside the project. Destroy trial copies and histories on completion or handled failure. Reconcile any abandoned copies and uncertain attempts after interruption. This example grant expires when the coordinator closes the case or after 24 hours, whichever comes first. Reconcile interrupted launches before closing. On expiry cancel unused slots and remove the private sheet after recording sanitized totals. A real request needs separate approval covering recipients, model IDs, data, host access, storage, charges and the attempt limit.

### Two assignments

For both treatments use a short approved task, the original request in `--goal FILE`, the full plan and the same permitted context. In the **standard** treatment keep all four lenses and active cards. The reader first challenges the premise, then reports numbered defects with a trigger, consequence, remedy and evidence. It separates owner choices from technical fixes.

For the **open** treatment add `--brief - --no-cards` and supply this assignment on stdin.

> Read the entire plan against the owner's goal, recorded decisions and the repository files it touches or should touch.
> 1. Challenge unnecessary scope, state or ceremony not justified by observed failures.
> 2. Trace scenarios, state transitions, interruptions and scoring or acceptance tables end-to-end: show how the plan could pass its own checks while violating the goal, or leave an outcome without a rule.
> 3. Verify exact insertion points, neighboring unedited rules, omitted docs or tests, platform limits and stated numeric budgets (recount words, turns or limits directly).
> Report only substantive defects with a concrete trigger → wrong outcome, propose exact replacement text, separate true owner trade-offs from technical fixes, and list what you could not verify (or state that no material issues remain).

In later rounds include the following sentence in the open brief or the standard task. Keep settled decisions and the neutral revision summary in the plan.

> Focus on the whole updated plan and on whether the latest edits introduced regressions, cross-section contradictions or budget overruns. Do not reopen settled `Decisions` without a concrete counterexample showing a broken constraint.

### Round report and stop order

Freeze the coordinator's assessment before reading replies. Reserve both slots and record revision, input digests, permissions and allowance before dispatch. Compare both manifests, actual delivery, model reports and the current source. Single commands can detect drift after both attempts have been spent. They cannot promise joint validation before either launch.

A sample report reads “Round 1, revision A, two of eight attempts used. Both readers received A. Only reader 2 noticed that a retry could reuse an old pass. Check R1 reproduced it. The revised test now starts with a pass and interrupts the retry on unchanged inputs. No open decision remains. Send the entire revised plan to two fresh readers.”

Keep the original reader, item number, passage, counterexample, impact, proposed edit and evidence for each finding. Merge common causes and preserve distinct examples. Mark each item `ACCEPT`, `REJECT`, `OWNER` or `UNVERIFIED`, with a reason and follow-up. Later silence cannot close an open item. Test the strongest counterexample before editing. Apply the first matching rule, including after round four.

1. Stop on missing authority, unreliable accounting, changed inputs, incomplete coverage, reader failure or model conflict. Report usable findings and missing coverage. Charge uncertain launches. Release a reservation only with evidence of no launch.
2. Pause on an owner decision or material missing evidence. An unrelated fix leaves that blocker open.
3. Stop when both readers and the coordinator covered the current substantive revision and no material issue or later material edit remains. Supported dismissals alone need no repeat.
4. Stop at four rounds or with fewer than two attempts left. Identify the last fully reviewed revision and every subsequent unreviewed correction.
5. After verified material fixes with no blockers, prepare the full revised plan for both readers under the same grant. Otherwise stop unresolved.

### Scoring the separate comparison

Freeze an uninformed assessment for each of two fixtures before opening the key. Use a corrected control and a flawed case with an unmentioned but readable dependency. For each fixture, pair reader A standard with B open, then A open with B standard. Match each reader's route, effort, context, timeout, tools and output limits across methods. A live trial requires its own eight-request grant. Wait for a no-send check that validates all eight prepared requests before spending any attempt. The single-reader pilot cannot provide that guarantee. A leak ends the trial. Missing answers, inaccessible evidence, unmatched conditions or incomplete delivery make the comparison inconclusive. An overlooked accessible file is a miss.

Remove identities, method labels, card references and revealing headings. Give an independent scorer the anonymized proposals and reference evidence. Publish all eight results including gaps, verified causes, blockers, unique additions, false fixes on the control, unresolved claims, checking time and cost. Compare each method's union with the same coordinator findings added. Retain standard on ties or any lost blocker. Recommend open only for a material coverage gain or a saving defined before the trial at equal coverage, within budget, with zero unauthorized transfers and no additional control errors. Use coverage gains alone when no saving threshold was agreed. The owner selects the method. A single run per cell leaves uncertainty about repeatability.

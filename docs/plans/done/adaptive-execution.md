# Adaptive execution

Approved experiment. Production routing and CLI defaults unchanged. Planning fingerprint `918cde72ca29542c`.

Base `4610bd5`. The two procedure edits in step 2 changed the fingerprint to `b5d8f2853c96f0da`. Worker and critic settings stayed unchanged. Only this plan and its ideas entry were pending at start. The draft check ran 169 tests with one Windows-only skip on macOS.

## Goal and evidence

Help a coordinator resume after interruption, report incomplete verification honestly and spend fewer runs on repeated checks. Keep idea critique, concurrency and load tests, independent review and acceptance for the risky case. Keep external review available within existing consent limits.

- **Baseline.** One owner report counts 17 internal launches and two external calls. A critic distinguished separate losses in one burst. Acceptance requested ordering and shutdown evidence again. The project check reported skipped dependency coverage with exit 0. No forced interruption or independent launch recount. Treat 10–12 total calls as a hypothesis.
- **Reuse.** The [local reader](../run-discipline.md#local-reader-follow-up) confirmed only two of four commits in a second run. Compare with Git and review records. Keep private transcripts and reader outside Git. Reuse [resume rules](../../../core/skills/plan/SKILL.md), [acceptance](../../../core/skills/verify/SKILL.md) and [routing tests](../../../tests/test_route_plan_attack.py).
- **Extra probe.** A shared build edit can affect a dependency audit even without changes in that language. Require project evidence of scope.
- **Proof.** After a forced stop, a fresh coordinator must identify the first unmet outcome and missing checks without repeating valid observations or declaring an incomplete run clean.

## Decisions

1. “Automatic journal” means capture at observable boundaries. Manual milestones alone can disappear. Test a local prototype before shipping any CLI. An unobservable agent result stays unknown. No background collection, raw logs, transcript import into the product or automatic external context expansion.
2. “Honest statuses” apply to the aggregate check. Preserve individual PASS, FAIL and NOT CHECKED observations and the original command exit. Use a project declaration of required checks, scopes and explicit exclusions plus observed outcomes. Never infer coverage from a successful exit alone when coverage is incomplete or disputed.

| First matching condition | Result | Closure and PR eligibility under this check |
|---|---|---|
| Confirmed failure, including a failed test alongside a skip | FAIL | No |
| Missing required result, unavailable tool for required scope, uncertain applicability or ambiguous execution | BLOCKED | No |
| All required checks passed, at least one gap exists and every gap has an explicit nonblocking reason | PASS_WITH_GAPS | Yes, disclose each gap |
| Complete required evidence and no gaps | PASS | Yes |

Pin applicability to an approved baseline. A branch that exempts its own required audit stays BLOCKED pending independent approval. Test that edit and a clean first run.

Other review, acceptance and Git rules still apply. Keep all reasons even when one failure takes precedence. The harness cannot change another project's exit contract.

3. “Adaptive depth” separates worker complexity, consequences of failure and affected components. A small concurrent change can lose data. Compare the proposed schedules offline before changing any policy. Keep worker tiers unchanged.

| Experimental risk | Plan critics | Judge |
|---|---:|---|
| Mechanical | 0 | No |
| Local, reversible | 1 | No |
| Bounded concurrency with recoverable effects | 2 relevant lenses | On disagreement |
| Irreversible loss, trust boundary or uncertain impact | 4 | Yes |

For the reported loss case, assume uncertain impact until bounded by evidence. This retains four critics and a judge. Reusing test observations could save reruns without saving any agent launches. Even if bounded, removing two critics and one uncontested judge would reduce 19 to 16 with everything else fixed. Account for the second reported judge separately before assuming further savings.

Retain current idea and review obligations, explicit markers, feature settings and permissions. Reuse a final review only when its scope and inputs match. No automatic paid calls. Defer pricing, general environment diagnostics, rule linting and critic rankings. Record confirmed model and effort separately from requests where available.

## Steps

- [x] 1. [deep] Prototype local run history in a disposable project and isolated home. Test the proposed `ah run start <name>`, `status`, `resume`, `report` and `finish` interactions with a private test driver. Use a generated run ID, repository and worktree identity, Base, fingerprint, step, attempt and ordered events. Capture check starts and results automatically in the driver. Keep driver records separate from subprocess text. Test a printed fake PASS followed by interruption. Include structured review and acceptance fixtures and reconcile missing verdicts with independent records. Compare interrupted, retried and completed histories with Git and independent records. Reject concurrent writers and ambiguous selection. Review: ah-reviewer and ah-security-reviewer before any persistent integration.
- [x] 2. [standard] Specify the aggregate contract in core/skills/verify/SKILL.md and docs/plans/verification-examples.md. Exercise a synthetic project adapter in tests/test_check_outcomes.py against all four rows. Include a zero-exit skip with explicit exclusion, a shared build edit, missing declaration for a skip, mixed failure and a successful rerun. Check closure rules in core/skills/plan/SKILL.md. Review: ah-reviewer.
- [x] 3. [deep] Test evidence reuse in the private driver and document the handoff in docs/plans/verification-examples.md. Bind allowlisted observations to criterion, command ID, revision, dirty inputs, environment and attempt. Exclude worker conclusions and free text. Reject stale, conflicting or partial evidence. Review: ah-reviewer in acceptance mode on sanitized observations and ah-security-reviewer on disclosure.
- [x] 4. [standard] Compare the table with tools/route.py and tests/test_route_plan_attack.py in a disposable simulation. Record paired results in docs/plans/adaptive-execution.md. Check all feature modes and missing lenses. Keep production routing unchanged. Review: ah-reviewer across all steps.

## Acceptance and release decision

- Start two same-named runs in separate worktrees. Kill one between check start and result. In a fresh session resume only that run, show unknown outcome and pending worker reconciliation, and refuse successful finish. Leave a worker alive and block retry until reconciled or stopped. Match run, step, check and active attempt. Deliver superseded results before and after the retry result and retain them only as history. Replaying a duplicate cannot advance the step. A damaged tail cannot erase earlier evidence.
- With unchanged inputs, an independent reviewer can inspect ordering and shutdown observations without rerunning them. Change a dirty input and require fresh evidence. Plant markers in excluded fields and verify absence from storage, reports and reviewer inputs.
- A zero-exit skipped audit blocks closure for shared or unknown scope. An explicitly excluded component yields a visible gap. A failing test wins over either. A complete clean retry passes while retaining history.
- Use identical fixtures for both schedules, including independent losses, reconnect, partial queue drain, ordering and shutdown. Record findings by defect, false alarms, internal and external counts, retries, elapsed time and unknowns. Report only modeled counts in simulation. Leave detection, actual overhead and savings unknown until paired independent trials. No adoption on missed baseline defects, lost mandatory coverage or unmeasured quality. Live comparisons require separate agreement.
- Run targeted tests per step and `make check` once at the end. Test any client changes in a fresh isolated session. Stop the experiment by discarding only its disposable state. Keep existing routing and manual resume available. Decide separately whether to ship a journal, enforce statuses or change defaults.

## Results

The final cross-step review passed and reproduced all 22 pairs. On macOS, `make check` exited 0 with 178 tests, 177 passed and one skipped (PASS_WITH_GAPS). The baseline restricts the [DACL test](../../../tests/test_windows_io.py) to Windows. The nine private fixture tests ran separately. No live provider or Windows run was performed.

The first three step reviews passed on the task branch (`70b00d2`, `f27f783`, `5b24327`). The history and evidence trials also received separate security reviews. No project material was sent to external reviewers.

### 1. Interrupted history

Four local POSIX tests ran with a disposable home and fresh processes for each action. The prototype used a fixed suite and synthetic review receipts. It assumes a trusted fixture directory. No installed command reads this history.

| Reproduction | Observed |
|---|---|
| Start the same name in two linked worktrees. Commit in the first. Kill its coordinator after the child prints a forged success. | Name lookup was ambiguous. The run ID selected only the correct worktree. Resume showed attempt 1 as unknown at the new Git revision. Finish and retry were refused. Reconciliation waited for the child to exit. |
| Retry and deliver attempt 1 results on either side of attempt 2 completion. Replay the current exit. | All three deliveries remained in history. Only the active check advanced to review. Missing or blocking verdicts kept the corresponding gate open. Matching independent review and acceptance receipts allowed finish. The second worktree stayed unchanged. |
| Hold the writer lock, retry a failed check, damage the tail or change HEAD after acceptance. | The competing writer was refused. The failed attempt remained visible. Truncated and malformed records left the earlier events readable and blocked writes. A new revision required a new check. |

Review exposed two counterexamples. A Boolean step or attempt could match integer 1, and a Boolean exit damaged replay. Strict integer checks now reject both before append. A commit after finish now directs the user to start a new run instead of retrying the closed one.

Requested effort and model stayed separate from unconfirmed values. This trial established recovery for observed fixture events only. It did not establish completeness for a live client or portability of POSIX locking.

### 2. Aggregate verification

Nine adapter tests and nine coordination tests passed. A fresh reviewer used the installed procedure link in an isolated home and a disposable project. A docs-only exclusion yielded PASS_WITH_GAPS. A skipped build audit yielded BLOCKED, including with a branch waiver. A simultaneous unit failure yielded FAIL and a complete retry yielded PASS. The reviewer allowed closure under this gate only for the excluded and complete cases. The trial supplied the entry path explicitly and used structured observations. It did not test automatic discovery or parse arbitrary project output.

### 3. Evidence reuse

Five new private tests and four history tests passed. A fresh reviewer accepted the [ordering and shutdown observations](../verification-examples.md#reusing-observations-for-independent-acceptance) without executing the queue. Independent probes also blocked finish after input deletion and blocked handoff after a driver change. The input digest covers the entire synthetic file. This experiment provides no assurance for real secrets or untrusted storage.

### 4. Paired routing simulation

All four [routing tests](../../../tests/test_route_plan_attack.py) passed. The driver read schedules from `route("codex", tier, project, home)` in a temporary project with an empty isolated home. It used the same worker tier and scripted reports for each pair. The fixtures assigned the loss before enqueue and ordering to data, the loss on retry, partial queue drain and shutdown to ops, and reconnect to users. Security returned an empty report. One standard critic covered ops in both schedules. Disagreement was injected between the data and ops reports for the bounded case. The model withheld the judge if a scheduled report was missing. This assumption goes beyond the CLI, which only advises on the requested counts.

| Risk and scenario | Worker tier | Baseline critics + judge | Adaptive critics + judge | Scripted findings received |
|---|---|---:|---:|---|
| Mechanical | Light | 0 + 0 | 0 + 0 | None in either schedule |
| Local, reversible | Standard | 1 + 0 | 1 + 0 | Loss on retry, partial queue drain and shutdown in both |
| Bounded, agreement | Deep | 4 + 1 | 2 + 0 | Baseline received all six. Adaptive omitted reconnect. |
| Bounded, disagreement | Deep | 4 + 1 | 2 + 1 | Same findings as bounded agreement |
| Bounded, ops report missing | Deep | 4 + 0 | 2 + 0 | Loss before enqueue and ordering in both. Baseline also received reconnect. |
| Irreversible loss, trust boundary or uncertain impact | Deep | 4 + 1 | 4 + 1 | All six findings in both |
| Uncertain impact, ops report missing | Deep | 4 + 0 | 4 + 0 | Loss before enqueue, ordering and reconnect in both |

The 22 paired cases covered `auto`, approved `manual`, unapproved `manual` and `off`. The first two modes produced the table above. The other two modeled zero calls across the four risk rows. In the missing-report cases both schedules retained ops as missing and counted the attempted critic. All cases modeled zero external calls, zero retries and zero false alarms from the scripted reports. The other review and acceptance obligations were outside these counts.

Actual detection, false alarms, retries, elapsed time, cost and savings remain unknown. The bounded schedule dropped the scripted reconnect report, which fails the adoption criterion for preserving baseline findings. Production routing and feature settings were untouched.

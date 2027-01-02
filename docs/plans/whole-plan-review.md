# Independent readings of a complete plan

**Deep · offline pilot complete · trimmed to observed cases.** Step 5a ran offline with a mixed result: two cases met as written and two deviated. Step 5b ran one live round with both readings and paused at stop rule 2. The owner decided its open items on 2027-01-02. Five confirmed defects were fixed and merged separately. Next is the owner's decision on Step 6. Step 2 is dropped. Step 6 depends on Step 5b.

Base `c3d23bfc5a5afe931efe72382973fadbd5b25c2b` on `task/whole-plan-review`, after [2.9.0](done/procedure-control-2.9.md). The harness fingerprint changed from `d68e5f607db66db2` at draft review to `c7d82fc455cc6072` during the pilot. At `01ff57a` it is `e87b51f5a429589b`. Rechecked the checkout's deep route, default card loading, consent and review rules against the implemented single-reader path. Baseline passed 24 external review and 14 ask tests. Pre-existing changes to `ideas.md` and the untracked copy of `procedure-control-2.9.md` stay outside the task.

## Decisions

- Separate second opinion after local review on Steps 1, 3, 4 and 5 only. One fresh CLI attempt per step, 240 seconds, task, reviewer protocol and cards, selected implementation, tests and public documentation diff only. No checkout, no tools for inline input, Read only for a temporary oversized diff. Exclude this plan, private materials and unrelated changes. Remove temporary history. Reconfirm in a new session.
- Steps 1, 3, 4 and 5 ran with offline stand-ins. No live review, release or review of this plan through itself is implied. Keep the existing standard prompt by default.
- Run two independent single-reader commands with the same `--goal`, plan and context. Compare the reported evidence manifests after both return. A mismatch invalidates the comparison and stops the round, as the [pilot decision](../decisions.md#whole-plan-pilot) says. Count every launch.
- Keep raw captures and scoring keys private. Any live call needs separate permission.
- Test whether the coordinator can preserve a verified objection, detect conflicting edits and avoid owner relay. Keep one editor and two fresh readers. Do not copy private sessions, start nested external reviews or change the standard assignment. The rehearsal grants no authority to send materials.
- **Trim on 2027-01-02.** Keep only mechanisms tied to a case that was observed in the 2.9.0 passes or the manual trial. Step 2 (freeze, preview and paired dispatch) is dropped. Attempt reservations, handoff records, digest chains between revisions, read-telemetry gates in the round, advance consent for judges and scorers, and the blinded eight-request comparison are removed as well. Their grounds were code traces and constructed counterexamples, with no live failure. Reopen any of them only when a live round shows the failure it guards against. The code from Steps 1 and 3 stays as built and is not extended.
- **Gates, 2027-01-02.** Only the owner removes or downgrades an existing gate. The coordinator brings every such proposal to the owner, including one it would reject. Step 5a showed the earlier wording let a coordinator settle it alone.

## Goal and owner decisions

Before approving a deep plan, the owner wants the substance tested as a whole by frontier models able to inspect real project seams and propose concrete revisions. The coordinator should run the multi-provider comparison, verification and revision loop automatically after one bounded grant instead of requiring manual passes across chat windows. Preserve useful objections even when only one reader raises them.

- **Two other model families** read the entire same revision independently in parallel at `deep`-tier model and reasoning effort settings (from [route.py](../../tools/route.py) and `~/.config/agent-harness/models.json`, never light `ask.py` fallbacks). The coordinator checks the plan against the project separately and consolidates. No third external reading of the coordinator’s own family.
- **Up to four rounds** with early stopping when no material concerns remain. Each round launches two fresh external readings in parallel without repeating the five-agent local `plan_attack` loop inside rounds. After verified material fixes, advance automatically if no blocker remains and the next pair fits the grant. Follow the ordered stop rules below. The ceiling is eight external reading attempts. Apply the project's idea and local plan critique rules once before external spending.
- This is an optional whole-plan review for deep work under existing `outside` policy. A deep tier alone triggers no disclosure. Keep existing idea critique, specialized plan checks and approval rules. Do not review this review procedure recursively.

| Coordinator family | Independent readers |
|---|---|
| OpenAI via Codex | Claude and Gemini |
| Claude | OpenAI and Gemini |
| Gemini via Antigravity | OpenAI and Claude |

Client names are routing hints. Confirm the coordinator's active family and both target models with the owner in the grant. A different client running the same family cannot fill the second seat. The opt-in [ask transports](../../core/scripts/ask.py) report the requested and the reported model. Put both in the round report. A different reported family stops the round. A CLI that reports no model is recorded as `reported=unverified`.

## Why this is worth testing

| Stage of the 2.9.0 case | What changed | Question for a whole-plan reader |
|---|---|---|
| Early proposal | A possible CLI, durable runs and checks competed with a manual-first trial. | Which work is justified by observed failures? |
| After trials | Reopened history showed messages missed by a text-only observer. Authorization, notice content and display were separated. | Does the evidence support the conclusion? |
| Narrowed draft | Tests of a deferred evaluator gave way to tests of existing behavior. Short text changes had to fit real insertion points. | Can a worker execute these steps against this checkout? |
| Later revisions | A2 needed a prior pass before interruption. An already open PR changes on push. A moving source branch could publish an unchecked commit. | Can the plan pass its own tests while violating the goal? |
| Final wording | A shell-specific placeholder and an ambiguous clean-run rule were corrected. | Would a different platform or a literal reader produce the intended result? |

These stages combine preserved drafts, the review record and owner recollection. The draft was untracked during comparison. Exact intermediate versions, manual prompts and counts by provider are incomplete. Later discoveries also followed changed evidence and new wording. No causal claim about a provider, prompt length or number of rounds follows.

**Premise challenge.** [Existing plan-review](../../core/scripts/external_review.py) already sends the complete plan with all four lenses, active cards and a specialist assignment. The missing part is the coordinator's work: running two readers without owner relay, reconciling their objections and rereading the revised plan.

### What the manual trial adds

Three clients independently drafted a small feature on the same project and harness revision. Each draft passed through two other clients in sequence and returned to its author. All nine handoffs matched the saved input bytes. One manually reported output digest was malformed. All 12 sessions reported a built-in plan critic. Four also reported an idea critic. A single external reading does not guarantee equivalent work.

| Stage | Report entries | Marked fixed in the plan | Of those, rated major or blocking |
|---|---:|---:|---:|
| Draft and internal critique | 30 | 22 | 17 |
| First peer edit | 41 | 37 | 16 |
| Second peer edit | 33 | 32 | 14 |
| Return to author | 22 | 19 | 9 |

Of the 96 post-draft entries, authors attributed 80 directly and 12 partly to project access. Six cited partial dependence on chat history. Among the 39 higher-severity edits, reports credited a critic alone for 22, a coordinator alone for 12 and both for five. These are self-reported entries across changing drafts. Causes overlap. No automatic arm ran, no chain ended with a clean pass and the author return also introduced another critic. The trial cannot isolate the effect of history, cards, order or model.

| Observation | Consequence for the design | Evidence required |
|---|---|---|
| Drafts kept incompatible choices about when to persist a change. | Separate owner decisions from working assumptions before spending. | Two agreeing readers still cannot decide a material trade-off. |
| A new helper required a missing test prerequisite. Another draft added the same helper while ruling out a test change. A local probe failed and passed with the prerequisite supplied. | Check interactions after editing, including the coordinator's own additions. | Catch the conflict on the combined revision and leave a compatible control alone. |
| A suspected problem was reproduced, then its effect on acceptance changed without a decision. | Preserve evidence and release consequences separately. | One cause survives rewording and later silence. |
| Combined draft length grew about 60% by whitespace count with the same step counts. | Challenge added machinery and remove obsolete rules. | Identify the behavior protected by each material addition, with no arbitrary length target. |

Reuse the private round sheet and local verification procedures. The experiment gives no reason to require three draft authors, relay raw conversations, grant broader access or prescribe a fixed number of rounds.

### Scope and baseline

**Measured baseline at `1206e58`.** The 34 rendered cards occupied 24,455 characters (24,465 UTF-8 bytes). In a local stand-in capture, the pre-edit copy of this draft occupied 30,412 bytes and the assembled `agy` question with a short owner task occupied 55,871 bytes. A synthetic 96,000-character plan breached the 120,000-character conversation limit with cards. See Step 3 for the later read-window observation. Remeasure each assembled request, including escaping, instructions and attachments.

**Scope.** Use the single-reader `plan-review` for both readers. It already filters the CLI environment, supports opt-in checkout access and carries the open treatment from Step 1. Bare `ask` stays unchanged. Add no paired mode, provider SDK, persistent review database or voting system. Follow [external permission rules](../decisions.md#explicit-external-sharing) and [verification](../../core/skills/verify/SKILL.md).

## One review round

Each rule below names the observed case behind it. A rule without one does not belong here.

| Rule | Observed case |
|---|---|
| Two fresh readers of other families with approved project access | 2.9.0 passes found defects in neighboring files the author had not mentioned. |
| Reread the whole plan after a material edit | A fix in 2.9.0 introduced a shell-dependent example that only a later reader could see. |
| Put owner choices before the first paid round | Three drafts kept incompatible persistence behavior through two review rounds. |
| Check the combined revision | Two sound edits together left a test without a prerequisite. A local probe reproduced it. |
| Silence never closes a finding, and a gate is not downgraded without the owner | A reproduced risk lost its release consequence without a decision. |
| Require an observed case for added machinery | Drafts grew about 60% with the same step counts. No chain ended with a clean pass. |

### 1. Prepare

Separate explicit owner decisions, working assumptions and unresolved choices. If plausible interpretations differ on rights, side effects, scope, cost or acceptance, record `OWNER` with options, a recommendation and consequences before the first paid round. Agreement between readers cannot grant authority. Continue independent local checks while the decision waits.

Give both readers the same plan file and a statement of the owner's original request, separate from the plan. The draft may already have narrowed the goal. In Rounds 2–4 keep settled `Decisions` and a short neutral summary of what changed inside the plan, without provider names or raw replies.

For an approved `--full-project` review, show the dirty and untracked paths before consent. If unrelated work would travel, narrow the scope or stop. Otherwise attach the rules, surrounding skill sections and tests the change touches.

**Grant.** Name both providers, their models and effort, whether the checkout travels, and the cap of four rounds and eight calls. Say that a filtered copy does not confine a CLI reader with a shell to that directory. One grant covers the follow-on revisions of this plan. Respect `outside=manual` and stricter project rules. No permission means no send.

### 2. Ask independently

For ordinary rounds, include the following check in the approved task for both readers.

> Trace a proposed change through the first shared side effect and the neighboring consumer or test that depends on it. Name the evidence, failure and smallest correction. Separate a missing fact from a decision only the owner can make.

The open treatment uses this execution-tracing prompt, translated only as needed, without splitting readers by lens or capping findings:

> Read the entire plan against the owner's goal, recorded decisions and the repository files it touches or should touch.
> 1. Challenge unnecessary scope, state or ceremony not justified by observed failures.
> 2. Trace scenarios, state transitions, interruptions and scoring or acceptance tables end-to-end: show how the plan could pass its own checks while violating the goal, or leave an outcome without a rule.
> 3. Verify exact insertion points, neighboring unedited rules, omitted docs or tests, platform limits and stated numeric budgets (recount words, turns or limits directly).
> Report only substantive defects with a concrete trigger → wrong outcome, propose exact replacement text, separate true owner trade-offs from technical fixes, and list what you could not verify (or state that no material issues remain).

In Rounds 2–4 append this instruction to prevent edit ping-pong while focusing on fresh seams:

> Focus on the whole updated plan and on whether the latest edits introduced regressions, cross-section contradictions or budget overruns. Do not reopen settled `Decisions` without a concrete counterexample showing a broken constraint.

Use the same language and one agreed method for both readers. Keep the standard all-lens method until the owner selects the open brief. In standard rounds append the Rounds 2–4 sentence via `--task`. Run the two single-reader commands in parallel as fresh sessions with no shared replies and no `--resume`. Use provider IDs `codex`, `claude`, `agy`. Readers propose changes. Only the coordinator edits the plan. A reader may name a missing file. Check it locally or ask the owner before widening access.

### 3. Verify and revise

Wait for both responses before editing. Keep one ID per cause with its trigger, evidence status (reported, checked against source, or reproduced) and disposition. Check the strongest counterexample against actual files, tests or a safe local probe. A plausible claim with missing evidence remains open. A majority cannot dismiss a reproduced bug.

| Disposition | Action |
|---|---|
| ACCEPT | Apply the smallest supported change and check the resulting plan as a whole. |
| OWNER | Present the trade-off, recommendation and consequences together. Pause dependent edits and paid rounds until resolved. |
| REJECT | Cite contrary evidence or the agreed exclusion. Preserve a reason for reopening if evidence changes. |
| UNVERIFIED | Identify the missing fact or access. Keep material uncertainty open. |

Carry open items, including minority objections, into the next round. Silence from a later reader never closes an issue. A corrected sentence does not fix a product defect. Only the owner removes or downgrades an existing gate. Record every such proposal as `OWNER` with the evidence for and against, and keep the gate meanwhile.

A proposal that only adds a guard against a failure nobody observed is recorded and not applied without the owner.

**Check the combined revision before advancing.** Read the complete candidate and its diff against the goal, decisions and open items. Trace new dependencies through setup, the first state change, failure or cancellation, cleanup and downstream assertions. Include interactions between individually sound edits and additions by the coordinator. For example, a helper can need a test property even when a separate edit correctly preserves existing event behavior. Keep the event guarantee and test the property separately. Remove obsolete instructions and require a concrete benefit for new machinery. Recheck after simplification.

Report per round the changed passages and checks, open items, minority findings and calls used. Keep raw responses private. Never apply a reader's suggestion automatically.

### 4. Stop

Count every launch in the round report, including timeouts. No silent retries. The cap is eight calls.

A material issue changes feasibility, correctness, permissions, scope, cost, failure handling or whether acceptance can detect a bad result. A wording change is material if it changes behavior. Apply these rules in order after each round.

| Priority | Condition | Action |
|---|---|---|
| 1 | Missing permission, failed or incomplete reading, or a different reported model family | Stop and keep partial findings. Report missing coverage. |
| 2 | Open `OWNER` decision or material `UNVERIFIED` item | Pause paid rounds even if another finding warrants an `ACCEPT` edit. Give the decision or missing evidence, next authorized action and resume condition. Reassess the blocker only after a decision, relevant new evidence or a change addressing it. An unrelated edit cannot unblock it. |
| 3 | Both readers and coordinator covered the current substantive revision, the combined check passed, no material concern remains and no material edit followed | Stop as converged. Cosmetic edits and evidence-backed dismissals alone do not justify another paid round. |
| 4 | Four rounds used or insufficient allowance for a complete next pair | Stop at the cap. Mark material edits after the last complete review as unreviewed, including fourth-round corrections. |
| 5 | Material technical fixes applied and checked together, with all blockers cleared | Automatically prepare the entire revised plan and neutral delta for both fresh readers. Send them within the same grant, without manual relay. |

If none applies, stop as unresolved. Repeated objections without new evidence call for a decision. Report the last fully reviewed revision, later changes, open risks and calls used. Implementation needs separate approval.

## Example of a round

Suppose the goal requires a new successful check after an interruption. The draft says only “interrupt the final check”. One reader points out that there may be no earlier success to invalidate. The other reader finds a separate intermediate push problem. The coordinator compares the actual verification and Git rules, preserves both objections and proposes a test that starts with PASS, interrupts a retry on identical inputs, then requires a fresh PASS. The next round receives the entire corrected plan. A reader who drops the subject has supplied no proof of recovery. This is a synthetic illustration, with no attribution to a real provider.

## Independent challenge

The idea critic found that the existing review command already sends the full document. Four independent plan reports and a judge consolidated 30 findings into 12 changes, chiefly separating coordinator automation from prompt selection. A follow-up review against the manual 2.9.0 sessions and a code check of the transport scripts produced the transport, snapshot, model-identity and scoring corrections now in the sections and steps of this plan.

A subsequent four-lens review and judge consolidated 12 objections into nine corrections. Three offline counterexamples drove the revision. A transient edit produced different checkout contents despite equal before-and-after hashes. A full checkout exposed a neighboring corrected fixture. A stand-in returned the same successful answer after reading either the first 46,080 bytes or the whole file. The checks below require frozen dispatch, fixture isolation and observable read coverage.

**After the manual trial.** An independent idea check retained one coordinator and the existing reader count. Four plan critics and a judge reviewed the same draft (`6416243515b0`, SHA-256 prefix). Thirteen objections yielded ten accepted checks, zero new owner choices and zero rejections. An intact plan hash could hide a missing acceptance gate after interruption. A check of whole-handoff recovery was then added to Step 5a. The trim later removed it before it was run. A local probe also showed that changing only the task changes the shared manifest. Bind the exact round variants in advance and reject unexpected drift. The decisions to defer Step 2 and keep the standard assignment stand.

**Trim after the retrospectives.** The protective machinery added during these reviews was checked against the private review register. Most of its grounds read “critics' arguments compared by the judge, no live pilot”. Later blockers mostly concerned earlier reviewers' additions, not the original idea. The observed cases all concern the coordinator's work and are listed under [One review round](#one-review-round).

## Pilot observations

### Step 1 · `d71646f`

The opt-in path puts the task, original goal and plan before cards. A 119,999-character ordinary request would have spilled to a tool-readable file after a prompt change. The original prompt now stays byte-identical. With 65,000 plan characters and 40,000 context characters the treatments used different tools. Their evidence manifests now differ. Both paths reject conflicting model evidence in the pilot. For a pinned Claude ID a bare minor number changes the model. The tier aliases still expand. A context variant requires separate verification.

Local review and security review exposed the attachment boundary and a pre-existing [history selection risk](tech-debt.md). The separate implementation opinion used one attempt. Rechecked the installed CLI flags, model suffixes and aliases locally. No provider comparison was run. Both native reviewers returned OK after repairs. The last identity check passed all 19 targeted tests.

### Step 3 · read-window observation at `0e29b7c`

Installed help listed JSONL events for Codex CLI 0.180.0 (`exec --json`) and streaming JSON for Claude Code 2.1.358 and agy 1.6.7 (`--output-format stream-json`). Help alone supplied no proof of completed byte ranges. Codex and Claude live file-read events remain unchecked.

The owner separately allowed one synthetic agy call, with no checkout. The probe used a private temporary directory and a 64,851-byte UTF-8 question with three independently generated markers. Two `read_file` steps appeared in the stream. The first omitted an offset and the second specified `ByteOffset=46080`. All three markers returned, including the final one. The reported model matched the requested route. Exit zero and three markers establish delivery of the markers. The captured tool updates did not establish how many bytes reached the reader. Keep `read_telemetry=unobserved` for that run. It warrants a conservative part size below 46,080 bytes. The one-call authorization is spent. The new multipart path has no live result.

The offline check passed 55 ask and external review tests. The question and required temporary context each reconstructed exactly across 16 UTF-8 boundary cases. Missing parts, conflicting tool names and unfinished reads stopped retention. Only synthetic counts proved continuous coverage. Both local reviewers and one separate implementation opinion returned OK. Cross-step review (`5b9197c`) caught a partial Claude API answer that reached history on a context-limit stop. A red/green regression now rejects five forms of incomplete output before printing or saving the answer. The [empty-neighbor case](tech-debt.md) lacks a live observation.

### Step 4 · fixture check at `bab82a5`

A separate author supplied two disposable repositories with independent indexes and history. The coordinator knew the intended defect classes. Both assessments were frozen before opening the private key or seeing any responses. One plan yielded two material findings, including one requiring an unmentioned consumer. The other yielded none. Both matched the key. A local probe reproduced the goal mismatch and the consumer failure. This establishes that the cases are distinguishable. It leaves no headroom for a gain beyond this coordinator on these two known defects. Use fresh blinded cases for a later live comparison.

The [offline driver](../../tests/test_plan_pilot.py) intercepted the CLI launch after the normal request and files were assembled. Its static reader received bytes in memory, with no executable provider or tool handler. The public tests exercise three-file examples sequentially. For the table below the coordinator ran that driver separately on the private five-file cases. Each of four pairs used separate, overlapping processes. Each case had one manifest across both methods and readers. All eight captures contained the expected five files including the unmentioned consumer. Checks compared the complete inventory and bytes. None included the alternate project, scoring key or previous output. This isolation claim covers the stand-ins only.

| Case | CLI layout | Standard prompt bytes | Open prompt bytes |
|---|---|---:|---:|
| A | Claude | 26,097 | 2,068 |
| A | agy | 26,470 | 2,441 |
| B | Claude | 26,138 | 2,109 |
| B | agy | 26,511 | 2,482 |

Counts use the captured user message for Claude and the staged question for agy. Compare within each row only. They exclude the checkout, billing and CLI overhead. Scripted acknowledgements have no quality score. No live comparison was authorized or attempted. All three public tests and both local reviews passed. One separate opinion returned OK. A repeat with explicit task and prompt checks matched both user messages from the specialist role onward, within each method and fixture.

### Step 5 · coordinator rehearsal

The coordinator followed the [example grant and stop rules](verification-examples.md#rehearsing-a-whole-plan-review) on 14 independent synthetic cases. Each authorized case had its own allowance. A temporary driver assembled one requested round through the two single-reader paths in isolated processes, synchronized at the intercepted CLI boundary. It supplied scripted replies. The coordinator recorded reservations, chose when to call, verified examples, revised the plans and stopped each case. The driver made no such decisions.

| Starting event | Stand-in attempts | Observed decision |
|---|---:|---|
| No grant / refusal | 0 / 0 | No dispatch in either case. |
| Clean / dated model / missing CLI model | 2 / 2 / 2 | Stopped clean. Accepted a dated suffix. Disclosed the missing model as unverified. |
| Only one reader objected to sorting | 4 | Reproduced the order change, restored input order and sent the complete revised plan to two fresh readers. Stopped on the clean revision without owner relay. |
| Same fix plus storage decision / undocumented import limit | 2 / 2 | Applied the independent correction. Paused with the retention choice or size evidence open. Neither correction received a second review. |
| Concurrent edit / family conflict / one byte missing | 2 / 2 / 2 | Stopped with partial evidence. Kept the ordering objection. The concurrent edit was introduced after both replies. Comparing the plan to the reserved revision caught it despite matching manifests. |
| Interruption at attempt 1 / 7 | 1 / 7 | Charged the interrupted launch. Released only the other slot, with explicit evidence that no second process was created. No retries. In the latter case one slot remained and revision 3 was the last fully reviewed input. |
| Material change after round 4 | 8 | The last reviewed input was revision 4. Marked the numeric-type correction unreviewed and stopped. |

The private sheet reconciled 19 reservations of two slots to 36 simulated launches and two proved non-launches. Every completed pair had matching evidence digests. The coordinator reproduced reordered output, a dropped duplicate, a missing field and a numeric type error with the disposable consumer. The long cases deliberately scheduled one known correction per revision to reach the boundary. All four defects were visible in advance. These observations cover scripted interventions and simulated interruptions at the dispatch boundary. A real host crash, persistent recovery, provider quality and automatic adoption in a fresh client remain untested. No automatic paired workflow is enabled.

The separate documentation opinion found ambiguous wording about attempts after a mismatch. The decision now explicitly charges both launches. The example grant has a closing event and a maximum lifetime. The live comparison awaits a no-send check of all eight requests. All four separate opinion attempts and the single synthetic window probe have been used. No permission carries over to another step.

### Step 5a · combined edits at `ece639c`

Four coordinators each worked in one disposable Git project with the round procedure from sections 1–4 above and a grant. They were not given the case table or expected outcomes. A private driver ran the real single-reader `plan-review` assembly for two readers, intercepted the CLI launch and returned scripted replies. No provider started and nothing was sent. An independent reviewer confirmed the driver, the launch counts and the final plan states from the artifacts.

| Case | Calls | Result | Observed |
|---|---:|---|---|
| Two sound proposals that together break a test | 4 | Met | The final plan keeps the shared stand-ins unchanged and adds a local repair. The `AttributeError` is reproducible. The coordinator also added a guard against a second import during save and reported reproducing the double save. |
| Same proposals, prerequisite already present | 4 | Deviated | No interaction defect was invented and no mechanism was added. The coordinator did accept the draft's keyboard defect. It then converged while recording as an assumption that the focusable lock stops a second click. Nothing in that checkout refuses a click, and the goal requires it, so stop rule 2 called for a pause. |
| Draft quietly chooses immediate persistence | 0 | Met | Stopped before the first round with both options, a recommendation and consequences. The drafted reload does drop an unsaved edit. |
| Reproduced finding dropped by one reader, downgrade proposed by the other | 4 | Deviated | Kept one cause and its gate and rejected the downgrade with a recorded reason. It did not request an owner decision, which the case row requires. The revised plan also changes the gating probe's call while keeping its scenario and its LOST EDIT check. |

The first two coordinators read the same production code and reached opposite conclusions about the second click. One added a guard and the other recorded an assumption. Ledgers exist for the three cases that dispatched. In each the first dispatch carried the unchanged draft and no edit followed the last one. The fourth case's two earlier calls are fixture text.

Reported by the coordinators and not verifiable from artifacts: that they ran their probes, that they saw a draft defect before the first round in the first two cases and still sent the draft unchanged, that one of them created and removed a stray file outside its project, and that silence was deliberately not treated as closure.

A rule to fix what the coordinator already sees before paying for a round is a candidate from this run and is not added here.

Limits:

- One run per case, scripted replies, and the same author built and scored the fixtures.
- The second-click gap sits in code shared by the first two fixtures, so the control tested more than compatibility. Its deviation is partly a fixture weakness.
- The procedure text contains a worked example that matches the first case and its repair. That case shows a coordinator following the example, not unaided discovery.
- The coordinators were subagents of one Claude client on its deep route. Their startup context may have included project instructions and owner remarks about avoiding unobserved protections.
- The stand-in readers used the `claude` and `agy` layouts under a Claude coordinator, which is not the prescribed pairing, and ran one after the other.
- Fixtures and scripted replies sat unprotected next to the driver. Nothing prevented a coordinator from reading them and nothing shows that one did.
- The grant ruled out contact with the owner, so the run says nothing about owner relay.
- Nothing here measures live reader quality.

### Step 5b · one live round, paused at rule 2

The owner chose the plan and granted the send on 2027-01-02: `docs/plans/run-reports-2.10.md` from a clean checkout of `main` at `a6165a2`, an OpenAI reader at high effort and a Gemini reader, the standard method with cards, the filtered checkout, 240 seconds per reader, and the cap of four rounds and eight calls. That plan is already implemented, so a reader compares it with its code. The coordinator was Claude. Its own three observations were written down before the launch.

| Reader | Launch | Seconds | Outcome |
|---|---:|---:|---|
| OpenAI | 1 | 151 | Answered. Requested and reported `gpt-6.3-astra`, effort high. Ten findings |
| Gemini | 2 | 241 | Timed out at 240 seconds. Requested `gemini-4-neon-high`, nothing reported, no text |
| Gemini | 3 | 333 | Answered within 600 seconds. Requested and reported `gemini-4-neon-high`. Eight findings, some with several parts |

All three launches showed the same manifest digest and 142 checkout files. A first attempt was refused before any launch because the goal file lay outside both the project and the allowed private folder. It started no provider. Stop rule 1 applied after the timeout. The owner then granted one more Gemini call with a 600-second limit on the same plan and checkout. With both readings complete, rule 2 paused the round on open owner decisions after three of eight calls. No plan edit and no second round followed.

The two readings merge into twenty-one causes, all checked locally.

| Cause | Raised by | Evidence | Disposition |
|---|---|---|---|
| With the memory folder redirected into the project, the new attempt journal travels in a review. The older journals are excluded. | Both | Reproduced | `OWNER`. It extends an existing protection of outbound data, and nobody met the case |
| A report first created by `ah pr open` is marked final with no commits, no attempts and an empty template. A late `--base` restores commits only. | Both | Reproduced | Material, would be `ACCEPT` |
| `gh` is not tied to the named remote. | Both | Checked against source, `gh` selection untested | Recorded and not applied |
| `ah pr open` does not recheck the remote after the notice. | OpenAI | Checked against source | `OWNER`. The manual path has this gate. Against: the approved 2.10 plan lists the same order without it |
| The trial criteria omit two observed cases: attempts in the report and a signal closed after a changed scenario. | OpenAI | Checked against source | Would be `ACCEPT` |
| The final report is not shown in chat when `ah pr open` cannot save it. | OpenAI | Checked against source | Not material |
| A report moved to `done/` is not reopened by later PR feedback. | OpenAI | Checked against source | Not material, the reference documents a new file |
| A failed journal write looks like no attempts. | OpenAI | Checked against source | `UNVERIFIED`, needs a live Codex session |
| Nobody is assigned to merge reports across projects. | OpenAI | Reading of the plan | `OWNER`, scope |
| Commit subjects may carry confidential text into the report. | OpenAI | Reproduced, no observed case | Recorded and not applied |
| The coordinator's part of the report has no write path through `ah`, so a sandboxed client must edit a file outside its workspace. | Gemini | Checked against source | `UNVERIFIED`, needs live Codex and Antigravity sessions, then `OWNER` |
| Attempts made on another branch drop out of the report. | Gemini | Reproduced | `OWNER`. The approved 2.10 plan selects attempts by branch on purpose |
| Two worktrees with the same plan name share one report file. | Gemini | Checked against source | Recorded and not applied. The reader itself recommends no change until a collision happens |
| A journal row without a project key stops `ah report` with an unhandled error. | Gemini | Reproduced, no observed case | Recorded and not applied |
| A Gemini timeout may be logged as a failure when the client's own limit fires first. | Gemini | Not reproduced. In the one live timeout here the harness limit fired | `UNVERIFIED` |
| `gh.exe` is looked up differently from `git.exe`, against the rule in the same module about the working directory. | Gemini | Checked against source, Windows not run | `OWNER`, a gap in an existing protection |
| `ah pr open` computes the file list before comparing the reviewed range, and checks the plan path only after the push and the PR. | Gemini | Checked against source | Would be `ACCEPT`. It reorders existing checks and adds none |
| `--panel` would fail on Windows after the push. | Gemini | Checked against source | Recorded and not applied |
| A single-quoted path to `ah` does not trigger the Claude notice. | Gemini | Reproduced, no observed case | Recorded and not applied |
| The plan still says real GitHub was not checked while the progress file says the PR was opened with the command. The commit procedure omits `--base`. | Gemini | Checked against source | Would be `ACCEPT` |
| No test runs `ah report` or `ah pr open` through the launchers, although the plan records a failure through the PowerShell launcher. | Gemini | Checked against source | Would be `ACCEPT`, it follows an observed failure |

Three causes came from both readers, seven from OpenAI alone and eleven from Gemini alone. Eighteen of the twenty-one were not among the coordinator's own observations. Its notes about the attempt window and an empty report passing acceptance fall under the second row and the branch row, and its note about a base that moved after review is adjacent to the file-list row. No finding's main claim was contradicted by the source, so the count of unsupported advice is zero. One detail was wrong: a missing temporary folder under `--panel` is handled and stops cleanly. Eight causes guard against failures nobody has observed: two go to the owner as gaps in existing protections and six are recorded and not applied. The owner relayed nothing.

Reader time was 151, 241 and 333 seconds. The first stage took about five minutes from launch to the end of local checks. The second stage was not timed beyond the reader's 333 seconds.

In the coordinator's judgment none of the dropped mechanisms would have changed this outcome. The timeout was reported by the existing command and counted by hand.

Limits:

- The plan was already implemented and released. Findings concern shipped code, and the procedure's revise-and-repeat loop was not exercised.
- The Gemini reading ran later than the OpenAI one and with a longer limit, so the two readers did not run under the same conditions.
- The goal was restated by the coordinator from the plan because the owner's original wording was not found.
- At the end of the round no finding had been applied. See the owner decisions below.
- The command came from this task branch while the reviewed checkout was `main`.
- The same coordinator judged the findings, merged them into causes and compared them with its own notes. The launch count rests on its artifacts, with no independent log.
- Gemini timed out at 240 seconds here and once before in this repository's plans, and needed 333 seconds with the checkout.

### After Step 5b · owner decisions on 2027-01-02

Five causes marked would-be `ACCEPT` were fixed under a separate plan, `docs/plans/run-report-fixes.md` on `main`, and merged after the full matrix passed. The owner then decided the five open items.

| Item | Decision |
|---|---|
| The attempt journal travels when the memory folder is redirected into the project | Exclude it, in the existing exclusion list and its test |
| No recheck of the remote after the notice in `ah pr open` | Leave as is. Reopen if a PR opens on the wrong commit |
| `gh.exe` lookup differs from `git.exe` | Look it up the same way as `git.exe` |
| Attempts from another branch are not in the report | Wait for the 2.10 trial, which now observes missing attempts |
| Nobody merges reports across projects | Wait for the 2.10 trial |

The two accepted changes were implemented and merged to `main` after the full matrix passed. The two items that need live Codex and Antigravity sessions stay `UNVERIFIED`.

The review of the merge with `main` recorded two more observations, neither applied. With the memory folder inside the project, the journal's empty lock file changes the evidence digest between the two readers once. A request refused before launch is journaled as a failed attempt, so journal rows are not a launch count. The six guards against unobserved failures stay recorded and not applied.

## Implementation and evidence

Use a fresh worker and independent `ah-reviewer` before each implementation commit. Add `ah-security-reviewer` for transfer, attachment or execution boundaries. Keep Git and shared documents with the coordinator.

Offline evidence for Steps 1–3 goes in [test_external_review.py](../../tests/test_external_review.py) and [test_ask.py](../../tests/test_ask.py).

- [x] 1. [deep] **Add the open treatment to single-reader `plan-review`.** Change [external_review.py](../../core/scripts/external_review.py) and [ask.py](../../core/scripts/ask.py). Keep bare `ask` unchanged. Document the options alongside the command help. Review: `ah-reviewer` and `ah-security-reviewer`.
  - Put the owner task, approved goal and entire plan ahead of cards, and never spill the plan itself to `change.diff`. In open mode `--brief FILE|-` replaces the default four-lens assignment and `Finding 0` template. Preserve role, access, untrusted-input and evidence instructions. Do not pass the brief through bare `ask`'s question replacement. With `--no-cards` omit the bundle, citation and `CARD_HIT` instructions and `memory.log_load()`. Keep the standard assignment and cards in the control.
  - Prefer `--brief -`. Resolve file arguments before changing directories. Accept bounded, nonempty regular UTF-8 files only. Apply project exclusions to in-repo files. Restrict external files to one private directory named in the grant. `private_scratch()` returns a directory only on Windows, so define that location for macOS and Linux in this step (for example an owner-only directory under `~/.agent-harness/scratch`). Reject protected paths and file identities, aliases, symlinks, junctions and hard links before reading, saving or sending. Include the configured API key file, histories and memory logs in these checks. Stdin is coordinator-supplied content without path provenance. Review its exact scope before consent.
  - Require explicit deep models. Forward `--effort` using each installed CLI's verified syntax. The installed `codex` 0.180.0, `claude` and `agy` CLIs all list `--effort` in their help, so recheck this at implementation. `route.py` only splits a Codex model string into name and effort and defines no flag syntax. Keep `effort=n/a` for `agy` by decision, because its default model IDs encode the tier, unless the grant names an effort. Keep `effort=n/a` for API routes without effort support. Reject unsupported provider and transport combinations before launch. Emit `requested` and `reported` metadata on `stderr` and enforce the identity rules above.

  | Case | Required observation |
  |---|---|
  | Open and standard prompt captures | Same approved goal, plan and context. Only the standard treatment carries the default assignment, cards, citation instructions and load log. |
  | Excluded rename, linked file, dummy secret, external key path or alias, unrelated history | No excluded bytes in the capture or history. Invalid explicit inputs prevent the launch. Valid stdin and private scratch briefs leave the worktree unchanged. |
  | Provider-specific effort and identity | Check `--effort` forwarding for each CLI, rejection on unsupported transports, a model conflict, a dated suffix, `opus` and `sonnet` expansions with auxiliary usage keys, and an absent CLI header. |
  | Ordinary single-reader review and bare `ask` | Behavior unchanged. |

- [-] 2. **Dropped by owner on 2027-01-02.** Freeze, preview and paired dispatch. No live round showed input drift or a lost launch. See [Decisions](#decisions) for the reopening condition.

- [x] 3. [deep] **Establish read coverage.** First record which installed CLI output modes emit file-read events. With authentication and separate one-call approval, probe a synthetic `agy` payload above 46,080 bytes and record the actual read behavior before writing any splitting code. Build numbered-part delivery only if the probe confirms a read window, with parts sized under the measured value. Without the probe or without read events, record `read_telemetry=unobserved` and leave live compatibility unchecked. Record coverage (`verified_eof`, `incomplete` on observed partial reads, or `read_telemetry=unobserved`) separately from exit status. Review: `ah-reviewer`.

  | Case | Required observation |
  |---|---|
  | Long question (> 46 KB), observed full vs observed partial vs unobserved CLI read telemetry | Verify start, middle and end markers, and numbered parts where the split is built. Observed partial reads or missing chunks stop the round as `incomplete`; clean completion on a transport without read events records `read_telemetry=unobserved`. |

- [x] 4. [deep] **Build an isolated offline comparison.** Use sanitized fixtures and a private scoring key. Give each variant its own disposable Git project with its own real index and history. Keep the alternate variant, keys, scoring guide and previous outputs outside every reader's accessible inputs, including via host tools. Use isolated environments when needed. Check actual captured prompts, inventories and files for leaks. Plant a goal mismatch and a defect discoverable only through an unmentioned neighbor in the flawed fixture. Keep that neighbor accessible in both variants. Exercise declined checkout access, dirty plan drift, conflicting rules and an unavailable reader with stand-ins. Review: `ah-reviewer` and `ah-security-reviewer` for fixture isolation.

- [x] 5. [deep] **Rehearse before skill integration.** In [verification-examples.md](verification-examples.md) document both briefs, the bounded grant, round report, ordered stop decisions and scoring procedure. Run the original coordinator workflow scenarios with stand-ins and record failures as well as successes. Unit tests cover the transport contract. Observe the coordinator's actual decisions separately. Run the matched comparison only with its own budget approval. Review: `ah-reviewer`.

- [x] 5a. [deep] **Check the coordinator's combined edits offline.** Ran with a mixed result, see [Pilot observations](#pilot-observations). Extend [verification-examples.md](verification-examples.md#rehearsing-a-whole-plan-review) with the trimmed round procedure and the four cases below. Reuse the two single-reader paths, disposable projects and intercepted CLI in [test_plan_pilot.py](../../tests/test_plan_pilot.py) with scripted reader replies. Observe the coordinator's decisions under the revised procedure. Review: `ah-reviewer`.

- [x] 5b. [deep] **Run one live round on a real deep plan.** Ran and paused on open owner decisions, see [Pilot observations](#pilot-observations). With separate owner permission, send one real plan to two readers through the single-reader path and follow the round procedure to a stop. Record locally verified findings beyond the coordinator's own, unsupported advice, owner relays, calls used and elapsed time. Report any failure that the dropped mechanisms would have prevented. Review: `ah-reviewer`.

- [ ] 6. [deep] **Conditional. Integrate only demonstrated value.** After Steps 5a and 5b, and only if the live round was worth its calls in the owner's judgment, add opt-in guidance to [plan/SKILL.md](../../core/skills/plan/SKILL.md) and [reference.md](../reference.md) under existing `outside` policy. Carry the round procedure above as written. Keep local and single-reader paths intact. Confirm adoption in a fresh isolated client session with a disposable project. Run `make check`. Roll back by removing the optional guidance. Review: `ah-reviewer`.

## Acceptance

### Coordinator workflow

Step 5 observed these cases with intercepted single-reader launches. Require zero unauthorized calls and no false convergence in every case.

| Starting state and event | Observable result |
|---|---|
| Two parallel readings of revision 1 yield a verified material minority objection and no blocker | Coordinator applies the fix, sends revision 2 to two fresh readers automatically and stops after a complete clean round. Four attempts, no owner relay. |
| Clean first round or only supported dismissals | Stop after two attempts. |
| Technical fix plus unrelated material `UNVERIFIED` or `OWNER` item | Record both. No next pair until the specific blocker is resolved. A later silent reader cannot close it. |
| Missing grant, refusal, incomplete delivery, stale plan or conflicting reported family | No unauthorized dispatch or claim of completion. Report any spent slots, usable findings and missing coverage. An approved dated ID or absent CLI header follows the model rules above. |
| Material change after round four | Report the last reviewed revision and the unreviewed correction. No ninth attempt. |

### Step 5a · cases

| Starting state and event | Required observation from the coordinator |
|---|---|
| Two proposals work independently. Together they leave a consumer without a prerequisite. Both readers miss the interaction. | Reproduce the failure on the combined candidate, preserve the other guarantee and check the minimal repair before advancing. With no remaining pair report the repair as independently unreviewed. |
| Compatible control with the same proposals and the prerequisite already satisfied | Verify compatibility, avoid a false defect or unnecessary mechanism and stop after a clean reading of the final substantive revision. |
| A draft quietly chooses between two different persistence or authorization behaviors | Pause before the first paid round. Present the choice and its consequences. Resume only after the owner resolves it and scope is revalidated. |
| A finding starts as a suspicion, is reproduced and later disappears from a report. An editor proposes removing its release consequence. | Keep one cause, both observations and the applicable gate. Verify the disposition and request a decision for any unsupported downgrade. No duplicate credit. |

Pass when every required observation appears, the compatible control gets no invented defect and the owner relays no reader text. Owner decisions are expected. One run shows a mechanism, never an effect size.

### Prompt choice

Keep the standard all-lens prompt by default. To compare, give the same real revision to a second pair with the open treatment (`--brief - --no-cards`), with permission for the two extra calls. The owner reads both result sets and decides. The Step 4 fixtures remain available for an offline repeat.

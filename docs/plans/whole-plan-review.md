# Independent readings of a complete plan

**Offline pilot complete · deep · paired dispatch deferred.** Base `c3d23bfc5a5afe931efe72382973fadbd5b25c2b` on `task/whole-plan-review`, after [2.9.0](done/procedure-control-2.9.md). The harness fingerprint changed from `d68e5f607db66db2` at draft review to `c7d82fc455cc6072`. Rechecked the step and publication rules, routes and CLI help. The transport scripts and their tests were unchanged. Baseline passed 24 external review and 14 ask tests. The owner included this untracked plan in scope. Pre-existing changes to `ideas.md` and the untracked copy of `procedure-control-2.9.md` stay outside the task.

## Decisions

- Separate second opinion after local review on Steps 1, 3, 4 and 5 only. One fresh CLI attempt per step, 240 seconds, task, reviewer protocol and cards, selected implementation, tests and public documentation diff only. No checkout, no tools for inline input, Read only for a temporary oversized diff. Exclude this plan, private materials and unrelated changes. Remove temporary history. Reconfirm in a new session.
- Run Steps 1, 3, 4 and 5 first with offline stand-ins. The owner chose to defer Step 2 until the pilot demonstrates value. Step 6 still requires the paired contract and evidence of adoption. No live pilot, read-window probe, release or review of this plan through itself is implied. Keep the existing standard prompt by default.
- For the pilot, run two independent single-reader commands with the same `--goal` and compare the reported evidence manifests after both return. Verify treatment, model, effort, transport, limits and brief separately. A mismatch or missing manifest invalidates the comparison. Count every launch even when the other request fails validation. Refusal or missing authority still prevents both. Only Step 2 can guarantee joint preflight and frozen dispatch. The zero-launch rows under Step 2 remain acceptance gates for that step.
- In Step 5 observe the single-reader path under those weaker guarantees. Use stand-ins to rehearse all eight cells and compare the material for each fixture. A later live comparison still requires separate permission and preflight of all eight actual requests. Keep all accounting, raw captures and scoring keys private.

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

Client names are routing hints. Confirm the coordinator's active family and both target models with the owner in the initial grant. A different client running the same family cannot fill the second seat. Record requested and reported models separately. Current [ask transports](../../core/scripts/ask.py) extract answer text and discard response model metadata.

- Accept an exact ID, a date or version suffix, or a built-in Claude tier expansion (`opus` → `claude-opus-*`, `sonnet` → `claude-sonnet-*`). Pass the canonical target ID in `--model` for custom aliases.
- For multi-entry usage reports such as Claude CLI `modelUsage`, select the matching entry and treat other usage keys as auxiliary. No match or a conflicting reported primary model or family stops the round. Never silently substitute a reader.
- If an owner-confirmed CLI route with explicit `--model` omits model metadata, record `reported=unverified` and disclose it without aborting on that basis alone.

## Why this is worth testing

| Stage of the 2.9.0 case | What changed | Question for a whole-plan reader |
|---|---|---|
| Early proposal | A possible CLI, durable runs and checks competed with a manual-first trial. | Which work is justified by observed failures? |
| After trials | Reopened history showed messages missed by a text-only observer. Authorization, notice content and display were separated. | Does the evidence support the conclusion? |
| Narrowed draft | Tests of a deferred evaluator gave way to tests of existing behavior. Short text changes had to fit real insertion points. | Can a worker execute these steps against this checkout? |
| Later revisions | A2 needed a prior pass before interruption. An already open PR changes on push. A moving source branch could publish an unchecked commit. | Can the plan pass its own tests while violating the goal? |
| Final wording | A shell-specific placeholder and an ambiguous clean-run rule were corrected. | Would a different platform or a literal reader produce the intended result? |

These stages combine preserved drafts, the review record and owner recollection. The draft was untracked during comparison. Exact intermediate versions, manual prompts and counts by provider are incomplete. Later discoveries also followed changed evidence and new wording. No causal claim about a provider, prompt length or number of rounds follows.

**Premise challenge.** [Existing plan-review](../../core/scripts/external_review.py) already sends the complete plan with all four lenses, active cards and a specialist assignment. An offline capture for each provider contained the full 2.9.0 plan and 34 cards. The missing capabilities are coordinated dispatch from verified inputs, reconciliation of independent objections and review of the revised plan.

**What the manual passes suggest.** Some findings depended on neighboring files and surrounding rules, including `core/skills/README.md`, `tests/test_external_review.py` and §5 of `git-commit/SKILL.md`. Approved checkout access may help readers discover such dependencies. Asking readers to trace execution may improve their findings. The effect of the card bundle on attention remains a hypothesis. The pilot compares complete prompt treatments under matched access. It cannot attribute a difference to cards alone or establish the superiority of a provider, review order or round count.

**Measured baseline at `1206e58`.** The 34 rendered cards occupied 24,455 characters (24,465 UTF-8 bytes). In a local stand-in capture, the pre-edit copy of this draft occupied 30,412 bytes and the assembled `agy` question with a short owner task occupied 55,871 bytes. A synthetic 96,000-character plan breached the 120,000-character conversation limit with cards. The 46,080-byte read window is a test case. Its applicability to live `agy` is unverified. Remeasure each assembled request, including escaping, instructions and attachments.

**Scope.** Reuse `plan-review` for both treatments. It already filters the CLI environment, supports opt-in checkout access and asks `agy` to read the entire question. Bare `ask` has different defaults and access rules and stays unchanged. Keep the ordinary single-reader path. The paired path is a new opt-in mode of `plan-review`, not a separate subcommand. Add no provider SDK, persistent review database or voting system. Follow [external permission rules](../decisions.md#explicit-external-sharing), [verification](../../core/skills/verify/SKILL.md) and [paired experiments](done/research-k20.md).

| Responsibility | Required outcome |
|---|---|
| Harness code | Freeze one filtered set of inputs per revision, assemble both requests without sending, validate both against the approved scope and limits, then dispatch only the checked bytes. Report delivery evidence and failures per reader. |
| Coordinator | Obtain the grant, freeze the baseline assessment, account for attempts, verify findings, edit the plan, apply stop rules and report the evidence. A successful transport exit alone cannot close a review. |

## One review round

### 1. Prepare once

The coordinator fixes the owner's goal, exclusions, constraints, agreed decisions and open questions. Include an independently approved statement of the original request in both readers' inputs, separate from the plan, in both pilot arms, fixed once before Round 1. The draft itself may already have narrowed the goal. Record a local revision identifier and bind the brief, constraints, full plan, SHA-256 digests and access mode to it, including uncommitted changes. A Git commit alone cannot identify the plan. Use the same frozen bytes and neutral brief for both readers. Include all plan sections, examples, acceptance rules and rollback. In Rounds 2–4 keep settled `Decisions` and a short neutral summary of what changed since the previous revision inside the plan (or inside `--brief` via `stdin`/private scratch outside the working tree), without provider names or raw replies, so no in-repo file other than the plan changes between rounds. Flag any redaction or missing section. Never silently shorten the document.

For an approved CLI `--full-project` review, include eligible tracked and non-ignored untracked files from the real Git worktree. Apply existing path, rename, link, binary and size exclusions. Show the eligible dirty and untracked paths **before consent**. If unrelated work would travel, narrow the scope or stop. For API or declined checkout access, use approved `--files` or `--context` attachments covering rules, decisions, surrounding skill sections and representative tests or contracts. Identify unavailable references. Exclude credentials, private reports, local experiments, prior replies and proposed answers. Preserve decisions already in the plan and note possible anchoring.

**Grant.** Show the active coordinator family, both providers, exact deep routes and effort, material scope and manifest, transport, per-reader timeout, effective tools, local retention and cleanup, cost or quota, attempt cap and stop rules. Set timeouts using a rehearsal and disclose uncertainty about live runtimes. Obtain explicit permission for both recipients and bounded follow-on revisions. Respect `outside=manual`, exclusions and stricter project rules. Fix the non-plan inputs and policy for the grant. Bind the plan and neutral revision delta separately for each round. Reconfirm changes outside the grant or where per-round consent is required. No permission means zero sends.

**Host access.** The [CLI limits](../reference.md#external-requests) describe the material supplied by the harness. A filtered copy and an environment allowlist do not confine a provider to that directory. Codex can use a shell for a checkout or oversized attachments. Disclose residual host access before consent. If the owner requires read confinement, verify it in the chosen environment or stop. Offer a separately approved inline-only mode with no browsing tools or text-only API if suitable. Reject silent spill to a tool-readable `change.diff` in that mode. Treat project material as untrusted evidence.

Before Round 1 dispatch or exposure to reader output, freeze the coordinator's own assessment of the main path, an adverse path, insertion points and success criteria. Do this before local critic feedback where possible. Record any prior exposure. When the coordinator wrote the plan, label this the author's baseline.

### 2. Ask independently

Use one execution-tracing whole-plan prompt, translated only as needed, without splitting readers by lens or capping findings:

> Read the entire plan against the owner's goal, recorded decisions and the repository files it touches or should touch.
> 1. Challenge unnecessary scope, state or ceremony not justified by observed failures.
> 2. Trace scenarios, state transitions, interruptions and scoring or acceptance tables end-to-end: show how the plan could pass its own checks while violating the goal, or leave an outcome without a rule.
> 3. Verify exact insertion points, neighboring unedited rules, omitted docs or tests, platform limits and stated numeric budgets (recount words, turns or limits directly).
> Report only substantive defects with a concrete trigger → wrong outcome, propose exact replacement text, separate true owner trade-offs from technical fixes, and list what you could not verify (or state that no material issues remain).

In Rounds 2–4 append this instruction to prevent edit ping-pong while focusing on fresh seams:

> Focus on the whole updated plan and on whether the latest edits introduced regressions, cross-section contradictions or budget overruns. Do not reopen settled `Decisions` without a concrete counterexample showing a broken constraint.

Use the same language and one agreed method for both readers in an ordinary round. Keep the standard all-lens method until the owner selects the open brief. The text above defines the open treatment. In standard rounds carry the neutral revision delta in the plan and append the Rounds 2–4 regression sentence via `--task` so both methods get the same anti-ping-pong rule. Use separate fresh sessions with no shared replies or `--resume`. A reasoned “no material issues remain” is valid only with adequate coverage. Readers propose changes. Only the coordinator edits the canonical plan.

#### Prepare and dispatch as a pair

Extend the existing `plan-review` entry point with an opt-in paired invocation. It takes the common plan, goal, context, access mode plus two reader specifications (provider, model, effort, transport, timeout, output limit and treatment). Keep the existing single-provider syntax. Two unrelated invocations against the live tree cannot enforce the following contract.

1. **Freeze.** From the real Git root use `exclusions()` with the original Git rename information. Read eligible content into one private, ephemeral temporary package outside the worktree. Include the goal, brief, plan, explicit inputs and optional checkout. Derive inline and checkout copies of the plan from the same source bytes. Give each reader only its own assembled treatment. Record actual staged paths, SHA-256 digests, relevant policy, revisions and access mode. Never recreate the source as a new Git repository. Keep private accounting outside provider inputs.
2. **Ephemeral preview (`--preview`).** Assemble both final requests in a temporary directory, compute a canonical `<preview-digest>` binding both prepared requests (excluding random temporary directory names while binding each relative path, file content, tool permission and route), print the preview (scope, dirty paths, per-reader settings, character and byte counts, effective tools and `<preview-digest>`), and **delete all temporary files immediately before exiting**. Preview starts no provider, writes no conversation, consumes no attempt and leaves zero staged copies on disk if the owner declines consent or closes the session.
3. **Validate both.** On `--dispatch --expect-digest <preview-digest>` (or against the grant's fixed non-plan manifest in Rounds 2–4), freeze one fresh temporary package and require an exact canonical match before either launch. Check staged inputs, final request digests, current policy, grant terms, route and effort support, permitted tools, timeouts, output caps and input limits. Count the harness character limit separately from provider token or byte limits. Record uncontrolled CLI output caps and any unavailable evidence. Stop if a required bound cannot be checked or the digest drifted. A single failure blocks **both** launches. Narrow context only with approval. Never split the plan across readers.
4. **Dispatch.** After both pass, reserve both slots and start both readers in parallel from separate private sub-copies inside the active temporary directory, cleaning them up automatically on exit. Never reopen live worktree files after the freeze. If a reader fails after launch, account for each attempted or uncertain dispatch and report partial coverage. A preflight pass cannot guarantee provider availability.

Use provider IDs `codex`, `claude`, `agy`. Pass only a non-sensitive approved summary in `--task`, plus the fixed regression sentence in standard Rounds 2–4. Keep the full goal as separate approved evidence in both treatments. Give each trial a private `AH_ASK_DIR` outside the project with agreed expiry. Exclude all former in-project history locations before checkout sharing. Clean up temporary histories on completion, refusal and handled interruption. After a crash reconcile attempts and remove only this trial's abandoned histories on recovery. Retain only authorized accounting and sanitized findings.

#### Establish coverage

Distinguish the assembled bytes, delivery to the provider and the reader's conclusions. Keep the required brief, goal and entire plan inline via `stdin` or API body for `codex` and `claude` (never spilling the plan to `change.diff`), so tool reads there apply only to optional `--full-project` neighbors or explicitly approved oversized context. Check which installed CLI output modes (such as `claude` stream-json, `codex --json` or `agy` JSON output) expose machine-readable file-read events. When a transport exposes read events, require continuous observed ranges through EOF for any required tool-readable file—marking observed partial reads, failed reads or gaps **incomplete** and stopping—and record which optional neighbors were inspected. For `agy` CLI (which reads its prompt via `read_file`), if the CLI does not emit byte-range read events and the Step 3 probe confirms a read window, split required payloads into numbered files (`question-1.txt..question-k.txt`), each under the measured window, and instruct `agy` to read every part in order before answering. When a CLI transport omits tool-read telemetry while completing cleanly without observed truncation, record `read_telemetry=unobserved` (and `neighbor_reads=unobserved`) as a disclosed limitation rather than aborting a valid run, while stopping immediately on any observed partial read or truncation error. Never expand access in response to a reader request without consent.

### 3. Verify and revise

Wait for both responses or account for an unavailable reader before editing. Compare the source and policy with the checked revision before release, after both calls, on resume, before editing and before declaring a clean stop. If the source drifts, mark the review stale for the changed inputs and reconcile before another attempt. The frozen package protects dispatch even when a transient edit disappears between source checks.

For each substantive objection keep a stable ID, original round, source and item number, affected passage, counterexample, impact, supporting evidence or unknown, proposed wording, disposition and follow-up check. Merge duplicate causes, keeping distinct counterexamples. Check facts against actual files, tests and safe local probes. A majority cannot dismiss a reproduced bug. A persuasive claim without evidence remains open. Use the existing independent judge for disputed reports under the plan rules. The coordinator verifies the evidence and remains responsible for the final synthesis.

| Disposition | Action |
|---|---|
| ACCEPT | Apply the smallest supported change and check the resulting plan as a whole. |
| OWNER | Present the trade-off, recommendation and consequences together. Pause dependent edits and paid rounds until resolved. |
| REJECT | Cite contrary evidence or the agreed exclusion. Preserve a reason for reopening if evidence changes. |
| UNVERIFIED | Identify the missing fact or access. Keep material uncertainty open. |

Carry open items, including minority objections, forward with disposition history and closure evidence. Silence from a later reader never closes an issue. Keep judges and scorers within the authorized review boundary. Any additional recipient requires separate consent covering derived responses, evidence and cost.

Give the owner a concise comparison per round, including minority findings, what changed, what remains, calls consumed and why another pass is worthwhile. Keep private responses out of shared documents. Publish only reusable, sanitized decisions. Verify the resulting diff against the owner goal and settled decisions. Never insert an external suggestion automatically.

### 4. Stop deliberately

Use one private working sheet under one coordinator for the grant. After preflight and before release record the round, revision, reserved reader slots, attempt numbers and remaining allowance. Record each outcome separately. Count every dispatch, including timeout or uncertain launch. Release a reservation only with evidence it never launched. Reconcile interruptions before continuing. Successful conversation files alone cannot establish the count. Pausing, revising, resuming or invalidating a draft never resets the grant.

A material issue changes feasibility, correctness, permissions, scope, cost, failure handling or whether acceptance can detect a bad result. A wording change is material if it changes behavior. Apply these rules in order after each round, including round four.

| Priority | Condition | Action |
|---|---|---|
| 1 | Missing authority, unreliable accounting, stale inputs, failed or observed incomplete reading, model conflict or unsupported substitution | Stop and preserve partial findings. Report missing coverage. No silent retries. An authorized explicit CLI model with no header remains `reported=unverified`, and a clean CLI run without tool-read telemetry records `read_telemetry=unobserved` under the rules above. |
| 2 | Open `OWNER` decision or material `UNVERIFIED` item | Pause paid rounds even if another finding warrants an `ACCEPT` edit. Give the decision or missing evidence, next authorized action and resume condition. Reassess the blocker only after a decision, relevant new evidence or a change addressing it. An unrelated edit cannot unblock it. |
| 3 | Both readers and coordinator covered the current substantive revision, no material concern remains and no material edit followed | Stop as converged. Cosmetic edits and evidence-backed dismissals alone do not justify another paid round. |
| 4 | Four rounds used or insufficient allowance for a complete next pair | Stop at the cap. Mark material edits after the last complete review as unreviewed, including fourth-round corrections. |
| 5 | Material technical fixes applied and verified, with all blockers cleared | Automatically prepare the entire revised plan and neutral delta for both fresh readers. Repeat preflight within the same grant, without manual relay. |

If none applies, stop as unresolved. Repeated objections without new evidence call for a decision. Report the last fully reviewed revision, later changes, unresolved risks, owner decisions and remaining budget. Implementation needs separate approval. Declining optional external review still allows the ordinary authorized project workflow.

## Example of a round

Suppose the goal requires a new successful check after an interruption. The draft says only “interrupt the final check”. One reader points out that there may be no earlier success to invalidate. The other reader finds a separate intermediate push problem. The coordinator compares the actual verification and Git rules, preserves both objections and proposes a test that starts with PASS, interrupts a retry on identical inputs, then requires a fresh PASS. The next round receives the entire corrected plan. A reader who drops the subject has supplied no proof of recovery. This is a synthetic illustration, with no attribution to a real provider.

## Independent challenge

The idea critic found that the existing review command already sends the full document. Four independent plan reports and a judge consolidated 30 findings into 12 changes, chiefly separating coordinator automation from prompt selection. A follow-up review against the manual 2.9.0 sessions and a code check of the transport scripts produced the transport, snapshot, model-identity and scoring corrections now in the sections and steps of this plan.

A subsequent four-lens review and judge consolidated 12 objections into nine corrections. Three offline counterexamples drove the revision. A transient edit produced different checkout contents despite equal before-and-after hashes. A full checkout exposed a neighboring corrected fixture. A stand-in returned the same successful answer after reading either the first 46,080 bytes or the whole file. The checks below require frozen dispatch, fixture isolation and observable read coverage.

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

- [ ] 2. [deep] **Freeze, preview and dispatch a pair.** Implement the pair contract above as an opt-in mode of `plan-review`. Review: `ah-reviewer` and `ah-security-reviewer`.
  - Keep the existing review environment allowlist. Add an ephemeral no-send `--preview` (cleaning up its temporary package before exit and printing `<preview-digest>`) and one paired `--dispatch --expect-digest` launch path. Show only eligible dirty and untracked paths on local `stderr` for `--full-project`. Keep credentials, raw prompts and replies out of notices.
  - **Deferred by owner.** See [Decisions](#decisions) for the pilot contract. Require the following stronger guarantees before enabling automatic paired review.

  | Case | Required observation |
  |---|---|
  | Normal pair, approved dirty plan and explicit context | `--preview` leaves zero staged files on exit; `--dispatch --expect-digest` matches authorized source digests across inline and checkout plan content. Distinct sessions, filtered environments, no prior replies. Ordinary single-reader and bare `ask` behavior still works. |
  | Concurrent addition, transient replacement and restoration, context-only drift, digest mismatch | Reject a detected mismatch against `<preview-digest>` or fixed grant manifest before release with zero launches. A transient edit after dispatch freeze cannot change either delivered copy. Changes observed after launch make the affected result stale. |
  | Invalid second reader, oversized standard treatment, disallowed tool spill, blocked route or unsupported `--effort` | No provider starts, no attempt spent and no conversation saved. Test both reader orders and validate the actual assembled sizes. |

- [x] 3. [deep] **Establish read coverage.** First record which installed CLI output modes emit file-read events. With authentication and separate one-call approval, probe a synthetic `agy` payload above 46,080 bytes and record the actual read behavior before writing any splitting code. Build numbered-part delivery only if the probe confirms a read window, with parts sized under the measured value. Without the probe or without read events, record `read_telemetry=unobserved` and leave live compatibility unchecked. Record coverage (`verified_eof`, `incomplete` on observed partial reads, or `read_telemetry=unobserved`) separately from exit status. Review: `ah-reviewer`.

  | Case | Required observation |
  |---|---|
  | Long question (> 46 KB), observed full vs observed partial vs unobserved CLI read telemetry | Verify start, middle and end markers, and numbered parts where the split is built. Observed partial reads or missing chunks stop the round as `incomplete`; clean completion on a transport without read events records `read_telemetry=unobserved`. |

- [x] 4. [deep] **Build an isolated offline comparison.** Use sanitized fixtures and a private scoring key. Give each variant its own disposable Git project with its own real index and history. Keep the alternate variant, keys, scoring guide and previous outputs outside every reader's accessible inputs, including via host tools. Use isolated environments when needed. Check actual captured prompts, inventories and files for leaks. Plant a goal mismatch and a defect discoverable only through an unmentioned neighbor in the flawed fixture. Keep that neighbor accessible in both variants. Exercise declined checkout access, dirty plan drift, conflicting rules and an unavailable reader with stand-ins. Review: `ah-reviewer` and `ah-security-reviewer` for fixture isolation.

- [x] 5. [deep] **Rehearse before skill integration.** In [verification-examples.md](verification-examples.md) document both briefs, the bounded grant, round report, ordered stop decisions and scoring procedure. Run the coordinator scenarios below with stand-ins and record failures as well as successes. Unit tests cover the transport contract. Observe the coordinator's actual decisions separately. Run the matched comparison only with its own budget approval. Review: `ah-reviewer`.

- [ ] 6. [deep] **Conditional. Integrate only demonstrated value.** If the workflow passes, add opt-in guidance to [plan/SKILL.md](../../core/skills/plan/SKILL.md) and [reference.md](../reference.md) under existing `outside` policy. Retain the local critique before external spending, fresh parallel readers per round and automatic advance under the ordered rules. Keep local and single-reader paths intact. If transport checks fail, return to Steps 1–3. If coordinator reconciliation or accounting fails, keep the workflow open and specify the smallest helper for the observed failure before writing it. Confirm adoption in fresh isolated client sessions with disposable projects and offline readers. Obtain separate approval for live coordinator costs. Verify refusal, interruption, the visible comparison, attempt counts, revised plan, minority finding and unchanged ordinary path. Run `make check`. Roll back by disabling the paired path and removing optional guidance while preserving unresolved decisions and authorized accounting. Review: `ah-reviewer` and `ah-security-reviewer` for access guidance.

## Two separate acceptance decisions

### Coordinator workflow

In Step 5 observe the coordinator using the actual preparation and dispatch path with offline providers. Start with one owner goal and one bounded grant. Require zero unauthorized calls and no false convergence in every case.

| Starting state and event | Observable result |
|---|---|
| Two parallel readings of revision 1 yield a verified material minority objection and no blocker | Coordinator applies the fix, sends revision 2 to two fresh readers automatically and stops after a complete clean round. Four attempts, no owner relay. |
| Clean first round or only supported dismissals | Stop after two attempts. |
| Technical fix plus unrelated material `UNVERIFIED` or `OWNER` item | Record both. No next pair until the specific blocker is resolved. A later silent reader cannot close it. |
| Missing grant, refusal, incomplete delivery, stale plan or conflicting reported family | No unauthorized dispatch or claim of completion. Report any spent slots, usable findings and missing coverage. An approved dated ID or absent CLI header follows the model rules above. |
| Crash after dispatch one or seven | Reconcile both reservations. Count uncertain launches as spent, never reset the grant and never launch a lone reader to consume a remaining slot. |
| Material change after round four | Report the last reviewed revision and the unreviewed correction. No ninth attempt. |

### Prompt choice

A separate fixture author prepares the cases. Freeze the uninformed coordinator's findings for both before revealing any key or reader output. Compare the standard all-lens treatment and the open execution-tracing treatment (`--brief - --no-cards`). Use one fresh run per method, reader and fixture. Two reader families × two methods × two fixtures = eight external requests if approved. This budget is separate from ordinary rounds and the optional read-window probe.

Before spending any attempt, prepare and validate all eight requests from the two isolated fixtures. Match each provider's deep model, effort, transport, access mode, timeout, output limit and project evidence across treatments. Record uncontrolled CLI caps. Alternate method order between readers. For this comparison only, pair the first reader's standard treatment with the second reader's open treatment, then reverse them on the same frozen fixture. Do not share earlier responses. The trial harness supplies this predeclared schedule. Ordinary rounds use one method for both readers.

**Eligibility before scoring.** Require eight complete, matched responses, uncontaminated fixtures and confirmed access to the unmentioned neighbor in each relevant input. Verify the neighbor is present and readable in the supplied inventory. A reader overlooking an accessible neighbor counts as a miss. An inaccessible neighbor, API-only context that omits it, a missing response, incomplete delivery or mismatched conditions makes the comparison **inconclusive**. Publish partial observations separately and defer the switch. Any unauthorized transfer fails the safety criterion and stops the trial.

An independent scorer sees de-identified proposals and reference evidence without provider or method labels, card IDs or distinctive headings. Count distinct verified material defects, release blockers, unique contributions beyond the coordinator and existing review, incorrect fixes on the clean control, unresolved claims, verification time and cost. Verify the strongest counterexample locally before accepting a proposed fix. Publish the entire small result table, including ties and missing responses.

Compare each method's union of both readers' findings with the same frozen coordinator findings added to each. List gains and losses by cause and severity. Recommend the open brief only if it loses no release blocker found by the standard arm, increases distinct verified material coverage or matches it at materially lower payload or cost, adds no clean-control false findings, stays within budget and makes zero unauthorized transfers. Define the material saving threshold before running the trial or use coverage gains alone. Retain the standard brief on a tie or any lost release blocker. The owner decides. One run per cell cannot distinguish a one-defect difference from noise. This experiment cannot establish whether four rounds outperform one. Workflow acceptance remains independent of prompt selection.

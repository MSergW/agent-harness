---
name: verify
description: Verification before claiming work is done — project check (tests/lint), direct ah-reviewer diff review, and cross-client native browser UI check loaded with ui-reviewer memory cards.
---

# Verify

Separate what was verified by execution from what remains unverified.

## Reuse current evidence

Reuse a completed observation or independent review when its result and scope are available and still match the required check. Match the command or scenario, applicable rules, relevant file contents (including uncommitted changes), and dependencies, environment or live starting state that can affect the result. For reviews, match the criteria, relevant diff and contracts. A rebase or a new session can preserve that match. An unchanged SHA alone cannot establish it.

Use the latest attempt for each check in scope, including a retry that was interrupted. Run any required check, independent review or acceptance whose evidence is missing, incomplete or stale. Preserve other current results. The full project check still needs evidence from the finished change after any applicable acceptance pass (§1). Cite the command or observation and its inputs. Ordinary changes can use the existing test output and review record.

For a small standalone mechanical edit, check the changed behavior directly and use the project's documented final check. Follow the [review rules](#2-independent-diff-review-ah-reviewer) if the edit is an agreed plan step or project rules require review.

## 1. Project automated check (Layers 1–2)

Run the project's documented check command (`make check`, `pytest`, `npm test`, `go test ./...`, etc., or `.harness/skills/verify.md` if present).
- Between edits run narrow package/module tests; run the full check once on the finished change after any applicable acceptance pass (§4).
- Never weaken tests, add skips, refresh snapshots blindly, or lower thresholds to pass.

Record the command, inputs, original exit or interruption, and individual `PASS`, `FAIL` and `NOT CHECKED` observations. Use the project's documented check contract to interpret the exit. An ordinary documented check can pass without extra configuration when it completes successfully and there is no evidence of missing or disputed coverage.

When coverage is incomplete or disputed, compare what actually ran against the approved baseline for each affected input, including shared build files. Record each omission and its reason, even alongside a failure. Apply exclusions only as approved. A docs-only exemption for the whole change cannot cover a mixed edit.

If the branch changes scope or the reporter is in doubt, require independent execution evidence, such as a trusted trace or a rerun with the approved checker on the current inputs. The disputed reporter’s own `PASS` is insufficient even if it lists every path. A proposed exemption does not block proven full coverage. Unknown scope or an unapproved omission keeps coverage open.

Use the first matching row for the aggregate result and retain every observed failure and gap with its reason.

| Condition | Result | Closure and PR eligibility under this check |
| --- | --- | --- |
| A check failed, as confirmed by an observation or the documented exit contract. | `FAIL` | No |
| Required evidence is missing, a required tool is unavailable, applicability is uncertain, or execution is ambiguous. | `BLOCKED` | No |
| All required checks passed, at least one gap remains, and each gap has an explicit nonblocking reason. | `PASS_WITH_GAPS` | Yes, disclose each gap |
| All required checks passed with complete evidence and no gaps. | `PASS` | Yes |

A zero exit can accompany a skip. A nonzero exit with unclear meaning leaves execution ambiguous unless another observation confirms a failure. Record attempts separately and retain superseded attempts in history. See the [synthetic examples](../../../docs/plans/verification-examples.md#aggregating-project-checks).

For a defect fix, record the reproduction conditions, expected result and comparable before/after observations. Reuse an existing red/green check or measurement from [diagnose](../diagnose/SKILL.md) when it matches the reported symptom. Without a matching baseline, record the defect as unreproduced and state what evidence is missing. For non-defect work, check the stated completion criterion.

If test sensitivity is in doubt, remove one relevant behavior in a disposable copy with dummy inputs and run the focused test. Require a failure for the intended reason in that copy and a pass on the intact change. A setup failure or a test that stays green supplies no evidence of sensitivity. Keep probe edits out of the working tree.

## 2. Independent diff review (`ah-reviewer`)

Use a fresh `ah-reviewer` for substantive code changes. Skip routine review for mechanical edits. Step commits still need reviewer OK under core/AGENTS.md §5.
- Give the goal, changed paths or commit range and unrelated edits to ignore. Leave out the worker's conclusions.
- For auth, permissions, secrets, crypto or untrusted parsing also use `ah-security-reviewer`. If unavailable load `"<AH_ROOT>/bin/ah" cards security-reviewer "<English terms>"` and disclose the gap.
- Fix concrete blockers, check sibling paths and the working case, then recheck the fix (max three rounds). Reconsider repeated failures. Record notes and pre-existing issues in docs/plans/tech-debt.md without restarting review. Record confirmed CARD_HIT once via `"<AH_ROOT>/bin/ah" hit <role> <card_id>`.
- Apply `second_opinion` per entry for deep changes or risks to data, access, money or concurrency, or on request. Use the agreed provider, material and attempt limit. Obtain any missing sharing consent, including anything outside agreed terms. After a refusal or no answer note "not sent" once and do not ask again for this plan. Normally after native OK, send the same stable revision without prior findings or verdicts. Set --base for committed steps. Check diff, attachments and tool access against consent. CLI --full-project needs explicit checkout approval. Resume only with consent for all saved messages including replies. Start fresh if scope narrows. Check findings locally against that revision and disclose coverage gaps.

For changed public behavior apply `docs_sync` to check relevant documentation against the diff. List unrelated drift separately.

## 3. Live system & UI verification (Layer 3 — when crossing seams or UI)

For non-UI integrations use a disposable real consumer or fixture and verify the resulting state, including failure or retry when relevant. For a fake, cite the upstream contract or captured example it models. Without that evidence mark compatibility NOT CHECKED. Identify what ran live. Reuse project .harness/skills/verify.md for routes, roles, data and cleanup.

Use the matching project checklist in `.harness/specialists/` (ui-verifier.md, ui-sweeper.md or ui-auditor.md) when present. For UI choose one mode. Verify the changed scenario by default. Sweep a section or audit by role on request. See specialists/ui-reviewer/ROLE.md in the bundle.

1. **Load UI memory cards first:** run
   ```bash
   "<AH_ROOT>/bin/ah" cards ui-reviewer --tags ui-verify --limit 0 --compact
   ```
   For a sweep or audit replace everything after ui-reviewer with `--tags ui-sweep --limit 0 --compact` or `--tags ui-audit --limit 0 --compact`.

   Before the first navigation or interaction with the tested UI, the coordinator records the applicable card IDs and a probe for each in the plan step or verification report. A probe without observation is `NOT CHECKED`.

   When delegating to a project browser role such as admin-verifier, pass the applicable card IDs and concrete probes in its brief before launch. Ask for the observed outcome of each probe. A text trace with state, actions and probe results is sufficient if the client cannot save screenshots. Report that limitation.

2. **Use the client's native browser tool** on a disposable local preview / test account (never production data):
   - **Antigravity:** delegate the scenario + relevant UI card checks to the built-in `browser` subagent (or `chrome-devtools` MCP when debugging console/network/a11y).
   - **Claude Code / Codex:** use configured browser MCP tools (`chrome-devtools`, Playwright, or Claude Browser).
   - Walk the user flow, check console/network errors, empty/error states, keyboard `Tab`/`Escape` focus, and narrow viewport (`~1024px` and mobile) when layout changed.

## 4. Result against the owner's words

Apply `acceptance` per entry for risky flows or on request. For independent acceptance send a fresh ah-reviewer in acceptance mode the original goal, decisions, criteria and sanitized observations, without the worker’s verdict. First link each criterion to its direct evidence. Obtain any missing observation before sending, or mark it NOT CHECKED with the reason. Supply live evidence from the browser or integration run. Where relevant include the requested entry point, resulting state, a user without permission, populated data and invalid input.

For a performance claim, compare baseline and candidate under matched inputs, configuration and environment. Alternate their order across pairs when noise may affect the result. Follow the agreed comparison and stopping rules. Record the command, versions, conditions, order and all per-trial observations, including the first run, failed runs, missing output and interruptions. Pair each target measurement with the protected outcomes from that same trial. Report the spread of results, how often a loss occurred and how large it was.

The planned series is one attempt. A separate retry starts a new series and becomes the latest attempt even if interrupted. Retain prior attempts in history. Apply the agreed rule to the latest attempt, with each trial's metrics kept together and any missing evidence recorded. A confirmed violation of a protected outcome or a result meeting the failure rule is `FAIL`. Missing or inconclusive evidence is `NOT CHECKED` unless the observations already establish a failure. `PASS` requires sufficient evidence for both the target and protected outcomes. Record the acceptance result separately from the project check in §1. See the [synthetic examples](../../../docs/plans/verification-examples.md#checking-a-performance-claim).

For independent performance acceptance, include the comparison and stopping rules, paired baseline and candidate observations from the latest attempt, its stopping or completion status, and any relevant earlier failure with its attempt identified.

Compare every observable outcome requested by the owner against real evidence:
- `PASS` — cite the exact command output, test, or live UI observation.
- `FAIL` — state how observed behavior differs from the request (fix before claiming done). Call a signal false only after repeating the original action with the same data and timing. Otherwise it stays open.
- `NOT CHECKED` — state why (e.g. preview not running, external API unavailable) and add to `PROGRESS.md` «Next» when handing off. Never infer live UI/integration `PASS` from unit tests alone.

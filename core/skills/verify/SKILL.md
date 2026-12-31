---
name: verify
description: Verification before claiming work is done — project check (tests/lint), direct ah-reviewer diff review, and cross-client native browser UI check loaded with ui-reviewer memory cards.
---

# Verify

Done means runnable evidence, not confidence. Separate what you executed from what remains unverified.

## 1. Project automated check (Layers 1–2)

Run the project's documented check command (`make check`, `pytest`, `npm test`, `go test ./...`, etc., or `.harness/skills/verify.md` if present).
- Between edits run narrow package/module tests; run the full check once on the finished change after any applicable acceptance pass (§4).
- Never weaken tests, add skips, refresh snapshots blindly, or lower thresholds to pass.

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

Apply `acceptance` per entry for risky flows or on request. For independent acceptance send a fresh ah-reviewer in acceptance mode the original goal, decisions, criteria and sanitized observations, without the worker’s verdict. Supply live evidence from the browser or integration run. Where relevant include the requested entry point, resulting state, a user without permission, populated data and invalid input.

Compare every observable outcome requested by the owner against real evidence:
- `PASS` — cite the exact command output, test, or live UI observation.
- `FAIL` — state how observed behavior differs from the request (fix before claiming done).
- `NOT CHECKED` — state why (e.g. preview not running, external API unavailable) and add to `PROGRESS.md` «Next» when handing off. Never infer live UI/integration `PASS` from unit tests alone.

# Verification reliability for 2.7.0

Approved scope. Base `90f3672`, clean main. Initial procedure fingerprint `b5d8f2853c96f0da`. Previous macOS suite had one Windows DACL exclusion. No public tag, release, merge, paid calls, real client materials, journal CLI or routing change. Roll back candidate edits on the task branch if required. Trials use disposable Git repositories and homes.

## Goal and evidence

A coordinator must catch partial coverage hidden behind success, reuse only current evidence, and demonstrate the path to a PR. Prepare a release candidate and test upgrading from the last published version.

- The idea review found a false pass. On the baseline a zero exit with tests and audit PASS, changes to Makefile and src/app.py and a branch exemption for Makefile returned PASS. The baseline adapter short-circuited on PASS and could not represent actual coverage.
- Require evidence when disputed. An exclusion proposal alone need not mean a file was omitted. Check both actual omission and complete coverage against the approved scope.
- Reuse the synthetic adapter, verification examples, update fixtures and installed entry. Keep ordinary documented checks simple. Do not copy raw reports or private prototypes into Git.
- Prove blocked and permitted outcomes in a fresh session. Measure repeated actions and missed cases separately from modeled savings. A local PR substitute proves only the local handoff.

## Steps

- [x] 1. [deep] Fix coverage in tests/test_check_outcomes.py, verify and verification examples. Test disputed, partial, missing and full scope, ordinary checks, exclusions, failure precedence and retry. Review with ah-reviewer.
- [x] 2. [standard] Align plan, verify, Git and handoff guidance for reuse and closure. Check a current observation and a stale one, plus the small-change path. Fix the historical changelog anchor against the tagged reference. Review with ah-reviewer.
- [x] 3. [standard] Run fresh Codex and autonomous trials in disposable projects. Exercise a light edit and a concurrent queue case, interruption, post-review edit, skipped and partial checks, a self-exemption, independent acceptance and local PR handoff. Record observed counts, timing and limits here. Review with ah-reviewer.
- [x] 4. [standard] Prepare VERSION and CHANGELOG.md for 2.7.0. Rehearse install from v2.6.0, preview, update and rollback offline. Compare links, generated profiles, user settings and hooks. Preview notes, review across steps with ah-reviewer and run make check. Apply the separate publication gate below.

## Review decisions

Four findings yielded three actions. In step 1 require independent execution evidence for a disputed reporter, even if it prints every path. Preserve the reason for each uncovered path. Distinguish an explicit per-file README exclusion from a whole-change docs-only exemption. In step 4 push the reviewed branch before dispatch and match the successful matrix SHA to the PR head. The candidate commit records local verification. Report the linked CI result on the PR to avoid invalidating the tested SHA.

## Results

1. The original PASS became BLOCKED without independent evidence and with only the source covered. Full coverage passed. A scalar path containing the required filename could also pass by substring. The adapter now rejects that shape. All 15 focused tests and both independent reviews passed. The verify procedure changed the fingerprint to `52b9faf9398d1003`. Routing was unchanged.
2. The four procedures now share verify's evidence rule. The isolated control ran one initial check, none on unchanged resume and one failing check after a dirty edit. Nine coordination tests and 15 outcome tests passed. Review OK. The historical heading and instructions were present at v2.1.0. Fingerprint `23f78ec10df53082` reflects the procedure edits with unchanged routing.

### 3. Fresh session and local PR trial

On macOS, two clean Codex CLI 0.180.0 app-server processes queried `skills/list` with a forced reload for the same disposable project. The isolated home had zero matches before installing the Codex profile and one enabled agent-harness entry afterwards. Neither query reported errors. This verifies discovery. The separate fresh workers were directed to use the installed skill, so unprompted model selection remains untested.

With unit success, six decisions matched the approved rules. A docs-only waiver allowed PASS_WITH_GAPS. Mixing docs and build edits with the same skip blocked closure. A branch exemption with a self-reported full pass and a trusted trace covering only source both blocked closure. Complete independent coverage passed. An interrupted retry superseded it and blocked closure. No false approvals or false blocks in these six decisions.

For the end-to-end trial, create a local Git project and bare origin. Combine a spelling correction with a FIFO consumer that treats zero as a stop signal. Queue integers then None before starting one thread. Keep the two-second join. Require exact delivery and no pending work at normal exit. The coordinator controlled Git and used a local pull request instead of a network service.

1. Input `[3,0,2]` initially delivered only `[3]` with two items pending. The first fix passed normal probes but removed the join timeout. Review stalled the consumer and caught the unbounded wait even though the fixture's original full check had passed.
2. End the session after recording hashes and observations. Reintroduce a stop on zero without committing. A fresh worker found the hash mismatch, reused the unchanged spelling observation without a separate rerun and repeated the affected queue probes. The added stall regression timed out before the correction. Afterwards the stalled caller returned with two pending entries and a live worker in 2.010 seconds. Empty, duplicate and zero-containing sequences drained in order.
3. Independent acceptance requested a trace. The observer saw puts of 3, 0, 2 and None followed by gets of those four values in order on one thread. Acceptance then passed. The coordinator ran one final `make check`, committed the three files, pushed to the local bare origin, checked the tip and generated `git request-pull` output.

Elapsed time from fixture readiness to handoff was 191 seconds including coordination. Four specialist or worker sessions took six turns (two workers, two review rounds and two acceptance turns). No external providers. This single controlled session boundary does not measure typical overhead, arbitrary crash recovery or a hosted PR service.

Review OK. The reviewer independently checked the six decisions, elapsed time, local request and tip, and reproduced the final check and queue trace. Discovery responses, turn counts, reuse decisions and the precise stall timing were observed during coordination without a separate transcript audit.

### 4. Release candidate

Step commits `e075e76`, `06b9c81` and `3c39224` passed independent review. The integrated reviewer repeated the false-pass and skill discovery controls. Setting VERSION to 2.7.0 changed the fingerprint to `5dcc9aa999195e1d`. No route change. Twenty focused release tests passed. The notes preview resolved three version-pinned links and anchors. On macOS, `make check` exited 0 with 183 passed and one Windows-only DACL skip out of 184 (PASS_WITH_GAPS).

Build the offline bootstrap from v2.6.0 (`4610bd5`). As in the [bootstrap fixture](../../../tests/test_bootstrap.py), redirect only the release URL in disposable sources to a local Git origin. Install all three clients, preview the pinned update, apply 2.7.0, then pin back to 2.6.0. The preview preserved the checkout and recorded state. Three skill links kept their identity, nine profiles matched their source instructions and retained permissions, and four user settings and three hook files stayed unchanged. Startup and guard commands ran with synthetic inputs. Rollback restored the original verification procedure and all nine profile files byte for byte. Native hook dispatch and live latest-version lookup were outside this test.

## Publication gate

Push only the reviewed task branch. Require the manual Test workflow on the exact candidate SHA before opening the PR. Record its link and results on the PR so recording evidence does not change the tested commit. A later merge or tag at a different SHA requires verification of that revision. No release authorization is implied.

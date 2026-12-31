# Close the gaps found in an autonomous run

Base cf29ecf (2.4.0, procedure fingerprint 7a6636b3c161a2aa). Branch task/run-discipline.

## Goal

An autonomous run of a five-step plan finished with one pull request and exposed gaps in the procedures. Its hand-written journal had wrong times and stopped before the end. UI cards were loaded after the browser check although the rule had been read. Steps ran in parallel without any rule for it. A second opinion set to `auto` could never run because consent was requested per send. A guide outside the edited files kept describing the old behavior.

Close these gaps by editing existing lines. Leave out state machines, gates, new procedures and a release.

## Decisions

The owner accepted these choices before implementation.

1. **Reconstruct a run from the client transcript.** A command that writes a journal depends on the discipline that failed. The reader stays a local experiment outside Git. Promote it to `ah` only after a second real run proves it useful. There is one example, one client and an undocumented format so far.
2. **Allow parallel steps in one checkout** when the plan marks them and their files do not overlap.
3. **Ask once for consent to a second opinion,** covering the whole plan. Stricter project rules still win.
4. The six `core/skills/*/SKILL.md` files grow by at most 1,200 bytes from 25,012.

## Steps

- [ ] 1. [standard] Local transcript reader with synthetic tests. Print only roles, models, times, verdicts, card IDs, check names with outcomes and commit SHAs. Report unknown outcomes as not established. Review: ah-reviewer.
  **Open for completeness.** The owner approved another local review. See the [follow-up](#local-reader-follow-up) for evidence and remaining limits.
- [x] 2. [light] verify §3. Record card IDs and probes before the first navigation or interaction with the tested UI. Review: ah-reviewer.
- [x] 3. [light] plan, Execute or resume. Define when steps may overlap and who edits shared files. Review: ah-reviewer.
- [x] 4. [light] plan, verify §2 and entry. Include consent in the one decision round and reuse the recorded answer, including a refusal. Review: ah-reviewer.
- [x] 5. [light] plan, Execute item 1. Search documents by the changed behavior and names. Separate documents made false by the step from older drift. Review: ah-reviewer.

A trial with a fresh client session needs separate approval because it runs about 20 agents. Until then the effect of steps 2–5 on a live client is NOT CHECKED.

## Status

Steps 2–5 passed independent review in the second round. The third round confirmed the final wording. The first round found two problems in step 4. A recorded consent ignored the transport, and a plan file could be read as permission. Consent now covers only the agreed terms and a new session confirms it once. The procedures grew by 1,194 bytes.

## Acceptance

1. The reader reproduces the agents, verdicts and commits of the original run. Marker strings planted in excluded fields never reach its output.
2. Damaged or incomplete input yields "not established" instead of zero or a pass.
3. The changed rules agree with each other and with the remaining procedures.
4. `make check` passes and the size limit holds.

## Local reader follow-up

The [2.6.0 experiment](done/2.6.0.md) kept the reader private. Its 23 synthetic tests passed. The reader now uses an inclusive UTC cutoff, separates earlier review rounds from a final verdict and ignores request replays. A check started at 10:01 with a result at 10:09 has an unknown outcome at 10:02. Conflicting results and incomplete rounds remain unknown in either input order.

The original run matched independent launch counts, verdicts and commit order. A second run matched the launch count and all three blocking rounds. Two of four commits had structured identifiers and matched Git in order. The other two were marked unconfirmed. Some reports lacked a unique explicit verdict. A client log alone cannot prove full coverage. Keep the experiment outside the CLI and compare with Git and the review records before relying on its results.

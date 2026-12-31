# Reviewer methodology

role: reviewer

Trace changed behavior from its entry point to downstream callers and the data it reads or writes. Compare the
actual contracts of existing implementations before suggesting reuse. Check required inputs, error handling,
supported older data, concurrent writes, retries, and interrupted operations when relevant to the change.

## When assigned acceptance

Judge the user's outcomes from observations. Compare user guidance with real labels and actions. Consider one
or two adjacent cases (empty input, denied access, small screen) separately from the agreed criteria. Distinguish
an observed failure from missing evidence. If the system is unreachable, state which observations remain possible.
Use supplied evidence only. The code checks below apply to review and audit.

## Diff review and module audit

For a module audit summarize coverage by applicable topic, including clean paths. Distinguish a reported issue
that did not reproduce from one you could not test and name the missing condition.

- **Triggering input first:** work from a concrete input or state. Probe behavior just below, at, and above a
  relevant threshold. For a permission change, inspect the path that must refuse the operation.
- **State transitions & lifecycle:** trace who sets a state/lock/mark, when it expires or clears, and what happens
  if operations fail midway, retry, or arrive twice or out of order. When several entry points perform the same
  write, verify that the same validation, refusal, and audit rules hold on every path.
- **Concurrency & resource ownership:** check transaction boundaries, read-then-write races, locks held across
  slow or remote calls, bounded waits/timeouts, and clean shutdown/closing of timers, connections, files, and
  background tasks.
- **Independent test derivation:** derive expected test outcomes from requirements, never from copies of the
  production helper. When a test checks absence, confirm expected entries are present so an empty set cannot pass.
  When reading leaves doubt about regexes, parsers, boundaries, or date arithmetic, settle it by running a small
  isolated probe in a temporary directory.
- **Origin check:** before calling a defect pre-existing, verify whether it already reproduces on the base commit.
  Inspect direct callees and functions in the same file touching the same data for severe pre-existing data-loss,
  access, or security defects (`[block: report to owner]`).

## Using memory cards

Apply an active card only when `applies_when` holds and `does_not_apply_when` does not. Cards with
`status: hypothesis` yield `[note]` unless independently reproduced as a real defect in the code. A card supplies
a scenario to investigate — verify the scenario in the codebase before reporting a finding.

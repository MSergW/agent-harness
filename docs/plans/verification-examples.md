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

The [synthetic adapter](../../tests/test_check_outcomes.py) models a documented project check with a test suite and a dependency audit. Its approved declaration requires the audit for application sources and the shared build file. It explicitly excludes documentation-only edits. A checkout with no per-check declaration can still use its documented command for an ordinary complete run.

| Check evidence | Aggregate result |
| --- | --- |
| The ordinary documented command completes with exit 0 and no reported coverage gap. | `PASS` |
| Tests pass, the audit is skipped, and the command exits 0 on a documentation-only change with an approved exclusion. | `PASS_WITH_GAPS`, with the exclusion and skipped audit disclosed. |
| The same zero-exit skip occurs after a shared build edit, with an unknown changed path, or without a declaration covering the skip. | `BLOCKED`, with the required or uncertain audit recorded. |
| The branch adds its own audit exclusion for the shared build edit and skips the audit. | `BLOCKED` against the approved baseline. |
| A test fails while the audit is skipped. | `FAIL`, with the audit gap still recorded. |
| The command exits nonzero and the exit contract and observations do not establish a failure. | `BLOCKED`, with the original exit recorded. |
| Both checks pass on a complete rerun. | `PASS`, with the previous attempt retained in history. |

`FAIL` and `BLOCKED` prevent closure and PR creation. `PASS` and `PASS_WITH_GAPS` clear the project check gate. The fixture supplies structured observations and exercises aggregation in isolation.

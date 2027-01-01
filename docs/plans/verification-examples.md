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

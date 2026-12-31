# Ideas

These proposals need a concrete example and a measurable outcome before implementation.

| Question | First experiment | What to measure |
|---|---|---|
| Can an agent answer more questions by reading the project first? | Ask for a feature that exists under another name. Repeat with a similar feature that does not meet the contract. | Unnecessary questions and incorrect claims that the feature exists |
| When does independent critique help? | Compare two reviews of a small change with known defects. Verify every finding on a disposable copy. | Confirmed defects, false alarms and time spent |
| How can a reviewer discover reusable code outside a diff? | Repeat the [helper discovery experiment](done/research-k20.md) with a different language and file layout. | Correct reuse suggestions and false positives on incompatible helpers |
| Would a bounded local release history help with frequent offline rollbacks? | Revisit only if repeated rollbacks justify it. Try keeping the five most recently used distinct previous releases alongside a stable active path. Verify a restore without network access and prune the oldest verified archive only after a successful update. Preserve local changes and client links. | Rollback frequency, time saved, disk use after 100 updates and recovery after interrupted cleanup |
| Can we shorten the Windows [update tests](../../tests/test_update.py) if CI slows down again? | The module took 94–138 s in the [parallel trials](done/ci-2.3.2.md#step-3-results). Profile repository setup, Git commands and installer calls separately. Compare the current module with two independent groups using disposable homes and repositories. Preserve the lock, recovery and rollback checks. | Median and worst Windows job time on the same SHA, module time, matching test IDs and outcomes, and failures under concurrent load |
| Can [adaptive execution](adaptive-execution.md) reduce repeated work without losing independent checks? | Interrupt a disposable run, classify incomplete checks and compare two review schedules on identical seeded defects. | Missing evidence, false passes, missed defects, launches and elapsed time |

role: reviewer
applies_when: Tests use a fixed date together with code that reads the current time, or move a clock forward.
does_not_apply_when: The code and the test data take time from the same injected clock, and the test never reaches a day boundary by accident.
status: hypothesis
weight: high
tags: tests, dates, flaky

Look for mixed clocks: rows stamped with real time and code called with a fixed time, or the reverse. Run the changed tests with the clock set to a later year, just before midnight in UTC and in the local zone, and at a month end. A simulated span of hours can cross midnight and legitimately trigger daily logic. Far-future sentinel dates can overflow when an interval is added. For process tests, wait for a readiness signal, not a delay, because load changes the timing.

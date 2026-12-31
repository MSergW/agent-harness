role: reviewer
applies_when: Code computes a window or eligibility from the current date, such as N days ahead, weekdays or year end.
does_not_apply_when: The date logic is a direct library call with no arithmetic of its own.
status: confirmed
weight: normal
tags: dates, calendar, edge-cases

Enumerate every day over several years with the clock fixed, including leap years and month ends. Compare with an independent property, never with a copy of the code's formula. A difference on any day is a finding; a few chosen dates miss it.

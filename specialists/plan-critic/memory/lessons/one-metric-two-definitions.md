role: plan-critic
applies_when: The same number, such as monthly usage, appears in more than one place: a page, a report, an alert or a limit.
does_not_apply_when: All places call one function with the same period and time zone.
status: hypothesis
weight: high
tags: metrics, reports, timezone

For each place write down the time zone of the period, the date field that assigns an item to it, the states included, and the source of the number. Any difference gives two totals for one month, and the customer will notice. Test an item created just before local midnight at a month boundary and finished after it. Demand one shared function rather than equal copies, and check that rounding never shows zero remaining use while the limit is being spent.

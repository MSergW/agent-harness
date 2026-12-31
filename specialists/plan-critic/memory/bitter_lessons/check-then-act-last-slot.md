role: plan-critic
applies_when: The plan checks a limit, quota or uniqueness before an action that is persisted later.
does_not_apply_when: The check and the write are one atomic statement or run under a lock that covers both.
status: hypothesis
weight: high
tags: concurrency, db, quotas

Ask what two concurrent requests do when only one slot is left. If both pass the check before either writes, the limit is broken. Demand a reservation or an atomic check and claim, and do not reject the finding because concurrency seems unlikely.

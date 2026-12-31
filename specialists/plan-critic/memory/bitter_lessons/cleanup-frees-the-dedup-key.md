role: plan-critic
applies_when: A unique key prevents a repeated message, report or job, and the rows that hold it are cleaned up after a retention period.
does_not_apply_when: The key outlives every moment at which the same event can be produced again.
status: hypothesis
weight: high
tags: retention, dedup, schedule

Compare the retention of the key with the period in which its event can recur. If a scheduler asks "was it sent this month" and the row lives one week, the event repeats after every cleanup. Tests and a short trial pass because the failure appears only after the retention period. Keep a small sent marker longer than the event period and purge only the heavy bodies. Also ask what happens to an event that had no recipient: its key must not block the send once a recipient is configured.

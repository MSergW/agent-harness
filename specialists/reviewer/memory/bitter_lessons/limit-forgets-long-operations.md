role: reviewer
applies_when: A concurrency limit counts short-lived reservations that later become running operations.
does_not_apply_when: One record is counted from the reservation to the real end of the operation.
status: hypothesis
weight: high
tags: limits, concurrency, ttl, audit

Set the limit to one, start an operation, wait longer than the reservation lifetime and start a second. If the reservation expires without being moved to the running operation, the limit covers only fresh work. Check every level that has its own limit, because the wiring may exist for one level and be missing for a group above it. Also check data pruned by age while a request still waits for its turn: the longest allowed wait must be shorter than that age.

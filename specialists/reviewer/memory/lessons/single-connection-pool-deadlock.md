role: reviewer
applies_when: A database pool is capped at one connection.
does_not_apply_when: Reads use a separate pool.
status: confirmed
weight: high
tags: db, concurrency, deadlock, audit

Look for a second query issued while a cursor or transaction is still open on the same pool. It blocks forever with no error. Check that tests have a watchdog that names the blocked query.

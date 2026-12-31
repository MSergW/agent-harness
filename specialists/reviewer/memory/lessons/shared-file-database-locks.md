role: reviewer
applies_when: Several processes write the same file-based database.
does_not_apply_when: There is a single writer process.
status: hypothesis
weight: normal
tags: db, locks, concurrency, audit

Check that every connection sets a busy timeout and a journal mode that allows concurrent readers. Check that long write transactions cannot overlap scheduled jobs, and that a lock error is retried or shown to the operator, not only logged. A busy timeout does not save a transaction that reads first and writes later: if another process writes in between, the upgrade fails at once. Such a transaction must take the write lock when it begins.

role: reviewer
applies_when: Code runs a conditional update or delete and then reports, logs or sends the result.
does_not_apply_when: The number of affected rows is checked, or a missing row is a documented success.
status: hypothesis
weight: normal
tags: db, concurrency, state, audit

For each conditional write find who reads the number of affected rows. If nobody does, another process may have changed or removed the row, and the code still reports success, writes a journal line or notifies another system. Run the write after a competing change and compare the report with the stored state. Zero rows needs its own branch: a conflict, a retry or an explicit nothing to do.

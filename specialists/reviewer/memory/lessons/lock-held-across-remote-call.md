role: reviewer
applies_when: Code calls a directory, API or remote host while it holds a database transaction, a mutex or another shared lock.
does_not_apply_when: The remote call has a short limit and nobody else needs the lock.
status: hypothesis
weight: high
tags: locks, network, concurrency, audit

Make the remote side hang and try an unrelated write. It must succeed. The remote call belongs outside the lock. After it, take the lock again and check that the settings and rights used for the call are still current, and refuse if they changed. Look for calls hidden inside helpers and callbacks that run under the lock.

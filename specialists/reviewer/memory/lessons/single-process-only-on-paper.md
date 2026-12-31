role: reviewer
applies_when: Correctness depends on one running process: an in-memory lock, a queue without claims, or a counter kept in memory.
does_not_apply_when: The storage itself enforces exclusivity, for example with a conditional update or a unique key.
status: hypothesis
weight: high
tags: concurrency, startup, deploy, audit

Start a second copy, as a deploy overlap, an extra worker setting or a manual run would do. If the only protection is a sentence in the documentation, list what is processed twice or lost. Require an exclusive lock taken at startup and held for the life of the process, released by the system after a crash, with a clear message for the second copy. Check that the lock covers the shared data, not only the host or the port.

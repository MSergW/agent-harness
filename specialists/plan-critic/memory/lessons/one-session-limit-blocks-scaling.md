role: plan-critic
applies_when: In idea mode the design scales an integration with parallel workers, machines or replicas.
does_not_apply_when: The external side's concurrency limits are documented and allow it.
status: confirmed
weight: normal
tags: concurrency, scaling, idea

Before accepting a worker or replica design, name the external system's limits per credential, session or licence, and where per-credential state lives. Ask whether the same credential can be used from two places at once.

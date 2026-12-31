role: reviewer
applies_when: On start a process launches jobs, fills a cache or reads other services before everything it depends on is connected.
does_not_apply_when: Startup is ordered explicitly, and a test performs the first run right after start.
status: hypothesis
weight: high
tags: startup, cache, wiring, audit

Restart the process and look at its very first run, not at a later one. List what starts work during construction, such as prefetches, schedulers and workers, and which optional dependencies are attached afterwards. A result computed too early may stay cached for a long time. Require the dependency before the first use, or an error when it is absent. For another service, wait for readiness with a limit.

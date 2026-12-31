role: plan-critic
applies_when: A plan adds a new job type, event or enum value that one separately deployed part produces and another consumes.
does_not_apply_when: The producer sends the new value only to consumers that declared support for it.
status: hypothesis
weight: high
tags: deploy, compatibility, queue

The usual deploy order does not cover this case. Consumers must understand the new value before the producer emits the first one. Otherwise old consumers fail those jobs, often with a permanent status. Ask who switches the producer on, how they know every consumer is updated, and what happens to items already queued. Rollback runs in reverse: stop producing, drain or cancel the queued items, then roll back the consumers.

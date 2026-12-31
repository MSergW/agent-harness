role: plan-critic
applies_when: A quota or spending limit is checked against a counter that grows when work finishes.
does_not_apply_when: Accepted work is reserved against the limit in the same transaction as its creation.
status: hypothesis
weight: high
tags: quota, queue, limits

Submit a burst while nothing has finished yet: every request sees the old counter and passes. Count accepted unfinished work too, or state the accepted overshoot in numbers. Check that a refusal happens before files are stored, so no orphans remain, and that cancelled or failed work releases its share. Ask what a new customer without history gets. Give the refusal a status that client libraries do not retry automatically.

role: reviewer
applies_when: A retry, delay, lease, deadline or queue position is kept in a timer, channel or in-memory map.
does_not_apply_when: The state is deliberately ephemeral and is rebuilt from durable storage on start.
status: hypothesis
weight: normal
tags: async, retry, state

Simulate a restart in the middle of the wait and name what is lost or runs twice. A stored row with a not-before time survives the restart where a timer does not. For scheduled work, stop the process across the whole due time and start it again: the missed run must be caught up once, or its skipping must be a stated decision.

role: reviewer
applies_when: A change adds something that grows with every event or request: rows, queue items, log lines, files, or one long-lived thread or record in an external system.
does_not_apply_when: The growth is already bounded by rotation, retention, a size limit or a clean-up that the code itself schedules.
status: hypothesis
weight: high
tags: storage, quotas, retention

Find what deletes or caps the growing store. If nothing does, estimate when it becomes a problem for its own system or for the external one, and report it as a block. One endlessly growing thread in an external system once made that system's sign-in unusable.

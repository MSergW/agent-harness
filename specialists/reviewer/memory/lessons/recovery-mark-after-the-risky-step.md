role: reviewer
applies_when: A job stops a service, moves data or takes a lock, and a separate recovery reads a saved mark to undo it.
does_not_apply_when: The step and its mark are written in one transaction.
status: hypothesis
weight: high
tags: recovery, state, ops

Cut the connection or kill the process right after the risky step and before the next line. Recovery must see that something was started. Write the intent before the step and the result after it, and let recovery check the real state, since the step may not have happened at all. Check that the mark is cleared only after the service is confirmed running.

role: reviewer
applies_when: An asynchronous or background operation records its failure for the operator.
does_not_apply_when: The status is persisted in the same transaction as the attempt.
status: confirmed
weight: high
tags: async, state, observability, audit

Restart the process after the failure. Check that the failure is still visible, with its reason, and that the operator can act on it.

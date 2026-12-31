role: reviewer
applies_when: A non-idempotent external action, such as a phone call, a payment or a sent message, can end with an unknown outcome after a crash, a timeout or a lost event.
does_not_apply_when: The action is idempotent by key, or its outcome is always confirmed synchronously before the code moves on.
status: hypothesis
weight: high
tags: idempotency, retry, api

Trace the unknown-outcome path. A retry is acceptable only after the external system confirms the action did not happen. Otherwise the record must be marked unknown and left for a person or a later reconciliation.

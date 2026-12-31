role: reviewer
applies_when: One save action writes several parts in separate transactions, or raises a revision before the last validation.
does_not_apply_when: All parts are validated first and written in one transaction with one revision.
status: hypothesis
weight: high
tags: forms, transactions, concurrency

Make the last part fail after the first has been committed. The person sees a refusal although part of the change is live, and the next save is rejected as a conflict with their own edit. Require all validation before the first write and one transaction. If the parts must stay separate, the answer must say what was saved and return the new revision. Then check that the page recovers without losing the typed text.

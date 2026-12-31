role: plan-critic
applies_when: A plan recognizes repeated requests by comparing their content or files.
does_not_apply_when: Equal content really means the same request for every caller, and results never expire.
status: hypothesis
weight: high
tags: idempotency, api, retry

Walk three cases. A person deliberately sends the same content again to get a fresh result: deduplication returns the old one. The earlier result or its files have expired: the caller gets a dead reference. A client retries after a timeout while the first request is still being stored: a lookup by content does not catch it without an atomic reservation. Prefer a request key chosen by the client. If clients cannot send one yet, first accept and echo their identifier, and add deduplication as a separate decision.

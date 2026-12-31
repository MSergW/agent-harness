role: security-reviewer
applies_when: One mail account or API credential is handed to many client-controlled or third-party applications.
does_not_apply_when: Each consumer has its own credential and the sender reputation is isolated from the main domain.
status: confirmed
weight: critical
tags: secrets, credentials, isolation

Check whether compromise of any one consumer can send as the organization's main domain. Require a separate sending domain or server, a credential per consumer and rate limits.

role: security-reviewer
applies_when: Login or abuse limits are keyed by client address in a bounded table.
does_not_apply_when: The limit is per account only, with no shared table.
status: confirmed
weight: high
tags: rate-limit, dos, security

Check that IPv6 is keyed per /64, not per address. Fill the table and check whether new legitimate clients get blocked or old entries evicted.

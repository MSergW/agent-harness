role: security-reviewer
applies_when: Trust, allow list or our-networks logic compares a network range the user entered.
does_not_apply_when: Containment is tested with a library on both bounds.
status: confirmed
weight: high
tags: network, allowlist, security

Enter an over-wide or misaligned prefix and check whether addresses outside the intended range become trusted. Check the first and last address, not only the start.

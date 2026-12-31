role: plan-critic
applies_when: A list of allowed addresses or principals can be empty, by default or when a field is left blank.
does_not_apply_when: Deny-all on an empty list is an explicit requirement and the operator is warned before it applies.
status: confirmed
weight: critical
tags: allowlist, auth, security

Ask what an empty list means. Check that it does not block the system's own servers, monitoring and operators. Prefer own sources always allowed plus the listed ones, or an explicit open mode backed by other protection.

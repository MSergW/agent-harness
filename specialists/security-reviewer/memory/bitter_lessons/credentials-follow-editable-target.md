role: security-reviewer
applies_when: The system attaches stored credentials to a request or connection whose destination comes from editable data.
does_not_apply_when: The destination is fixed in code or editable only by the role that owns the credential.
status: confirmed
weight: critical
tags: ssrf, secrets, credentials

For each credentialed outbound call, list every route that can change the host, URL, address or name-to-address mapping, including check parameters, rules, list entries and history restore, and the right each route needs. A right weaker than the one that set the secret is a finding, and so is one name or address owned by two records.

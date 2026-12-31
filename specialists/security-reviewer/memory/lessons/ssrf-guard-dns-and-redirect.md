role: security-reviewer
applies_when: An outbound fetch is guarded by an address check.
does_not_apply_when: The client pins the resolved address and refuses redirects.
status: confirmed
weight: high
tags: ssrf, network, security

Try a name that resolves to loopback or link-local, and a redirect to another host. Check that the guard runs after resolution and on every hop, and that secrets and auth headers do not follow a redirect.

role: plan-critic
applies_when: A plan adds, moves or removes a reverse proxy, port proxy or TLS termination in front of services.
does_not_apply_when: Nothing downstream uses the client address.
status: confirmed
weight: high
tags: proxy, network, security

List every consumer of the client address: logs, bans, allow lists, rate limits, displayed addresses. Check the trusted-proxy setting at each hop and where bans are enforced and lifted. If the proxy address is allowlisted and the real address is not passed, every ban silently stops.

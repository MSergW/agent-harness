role: plan-critic
applies_when: A plan limits who may connect to a service by source address, such as only the proxy or gateway.
does_not_apply_when: Every client is guaranteed to reach the service only through that proxy.
status: confirmed
weight: high
tags: allowlist, network, proxy

List client locations: outside, the same network, another site. For each, say what the name resolves to, including split-horizon or internal DNS. Show that an internal client connecting directly is not refused, or why it cannot happen. Object to a design where the same address must be written differently by client location.

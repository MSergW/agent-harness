role: plan-critic
applies_when: A design routes traffic between hosts on the same network through a gateway or proxy.
does_not_apply_when: Policy requires that inspection point, or the traffic is small control traffic.
status: confirmed
weight: normal
tags: network, proxy, performance

Estimate the volume, such as files and backups, that would pass through the gateway. Name the added load and the single point of failure, and check whether the peers can talk directly.

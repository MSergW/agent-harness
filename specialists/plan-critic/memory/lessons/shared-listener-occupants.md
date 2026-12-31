role: plan-critic
applies_when: A plan takes over or changes a shared listener, port, proxy, firewall or config slot.
does_not_apply_when: The resource is provably unused and the control path is on a separate host or port.
status: confirmed
weight: high
tags: network, proxy, config

List current occupants from the tool's effective configuration dump, not by searching folders, which can skip linked config. Count the system's own panel and earlier config as occupants. Name the recovery path if the change cuts the operator's own access, and check that every include points to a file that exists when validation runs.

role: plan-critic
applies_when: Automatic blocking escalates from one host to all hosts or to a global list.
does_not_apply_when: Blocking is local and short-lived.
status: confirmed
weight: high
tags: security, rate-limit, network

Ask what protects known legitimate sources: earlier successful logins from that address, declared customer addresses, a global allow list. Ask who notices a wrongly banned customer first and how quickly it is undone.

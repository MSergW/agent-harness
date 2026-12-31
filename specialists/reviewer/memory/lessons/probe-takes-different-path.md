role: reviewer
applies_when: A new check, monitor or tool reaches managed hosts by a route other than the existing automation does.
does_not_apply_when: The new component reuses the existing connection resolution, or every target is directly reachable.
status: confirmed
weight: normal
tags: network, monitoring, ops

For one host behind a gateway, one reachable only through address translation and one on a shared network, trace which address and hop the new code uses. Compare with the existing automation. A name that resolves to the gateway itself makes the check pass or fail against the wrong machine.

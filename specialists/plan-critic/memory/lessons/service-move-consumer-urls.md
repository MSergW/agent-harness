role: plan-critic
applies_when: A service changes scheme, host or port, for example moving behind TLS or a gateway.
does_not_apply_when: The address stays identical for every consumer.
status: confirmed
weight: normal
tags: network, tls, migration

Find every configured consumer of the address: deploy variables, health checks, workers, monitoring. Name the step that updates each one before the old address stops answering, and the order of deploys between dependent components.

role: plan-critic
applies_when: A plan sends alerts about failures through channels that can fail themselves, or probes a channel with stored credentials.
does_not_apply_when: Channel failures are shown only in a place that does not depend on any channel.
status: hypothesis
weight: high
tags: alerts, credentials, ops

Turn every channel off and count what is created: an alert about a failed alert must not create another one. The failure must be visible somewhere without channels. After an authentication error, automatic probes with the same password can lock the service account for other systems too. Require a pause until the settings change or a person asks for a retry, while temporary network errors may still be retried.

role: plan-critic
applies_when: Critic rounds changed the entry point or model of a feature away from what the owner literally asked for.
does_not_apply_when: The owner explicitly approved the new entry point after seeing where it lives.
status: confirmed
weight: critical
tags: scope, requirements, review

In judge mode compare the final model with the owner's literal request. Flag added entities, windows or steps, and say which simpler option was dropped and why. A fix to a critic's concern that moves the feature needs the owner's confirmation.

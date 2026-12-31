role: plan-critic
applies_when: A plan step proposes a major or breaking release of a shared library or kit.
does_not_apply_when: A consumer actually depends on the behaviour being removed.
status: hypothesis
weight: normal
tags: release, compatibility, versioning

Ask which consumer breaks and why an additive or opt-in change would not do. Without a named incompatibility, the escalation is an objection.

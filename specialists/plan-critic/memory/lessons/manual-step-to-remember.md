role: plan-critic
applies_when: A proposal relies on a manual step such as changing settings during an upgrade, a one-off record or a component outside managed configuration.
does_not_apply_when: The owner accepted a temporary manual step that is recorded and visible.
status: confirmed
weight: normal
tags: ops, config, automation

Flag any step the operator must remember to repeat or undo outside the managed system, and say what breaks when it is forgotten. Flag bespoke setup where existing automation already covers this kind of component, and propose extending it.

role: plan-critic
applies_when: A plan moves a project onto a shared UI kit, library or template while promising that nothing visible changes.
does_not_apply_when: The owner has decided which side wins by default, and exceptions are listed.
status: hypothesis
weight: normal
tags: ui, migration, decisions

Ask before the first step which side wins by default. Keeping the local look means an override for each difference, and each one can break on the next release of the kit. Ask for a count of the overrides, who removes them and when. Prefer the shared behaviour by default, with a short list of exceptions the owner approved.

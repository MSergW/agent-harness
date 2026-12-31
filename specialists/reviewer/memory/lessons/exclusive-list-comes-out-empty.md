role: reviewer
applies_when: A computed list is applied exclusively: allow only these, delete what is missing, revoke the rest.
does_not_apply_when: The list is only added to and never used to exclude.
status: confirmed
weight: high
tags: allowlist, empty-state, safety

Trace the input where every item is rejected, unparsable or unread, the input where the source is unreachable, and the one where it answers but the listed object, such as a group, was renamed or deleted: not found must not read as zero members. An empty or partial list must stop the step with a visible reason. It must not apply allow nobody, open to everyone, or delete everything.

role: reviewer
applies_when: A change adds or tightens validation of a field in records that already exist.
does_not_apply_when: Existing records were migrated or checked against the new rule before the release.
status: hypothesis
weight: normal
tags: validation, compatibility, migration

Take a record that breaks the new rule and perform actions unrelated to that field: rename, disable, delete. If the whole record is validated on every write, the person cannot even switch it off. Validate only what this write changes, or allow disabling without the check. Ask how many stored records break the rule today and how their owner learns about it.

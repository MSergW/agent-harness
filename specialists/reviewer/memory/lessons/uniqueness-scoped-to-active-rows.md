role: reviewer
applies_when: A rename, lookup or link rewrite keys on a field that is unique only among active rows.
does_not_apply_when: The field has a global unique constraint.
status: confirmed
weight: normal
tags: db, uniqueness, soft-delete

Add an archived or deleted row with the same value and check the change neither rewrites nor matches it. Check lookups that should exclude inactive rows and those that must include them.

role: plan-critic
applies_when: A plan adds an archived, disabled or inactive state, or moves or restores records in bulk.
does_not_apply_when: The entity has a single reader and nothing caches or syncs by revision.
status: confirmed
weight: high
tags: state, db, lifecycle

List every reader: exports, syncs that delete stale objects, search, external APIs, caches by revision. Say what each does with the new state or migrated records. Require revision bumps for migrated or restored records and a warning to the operator for destructive effects. List every path that enters the new state too, since a hook on one path misses the others. In SQL, check that a "not equal" filter does not silently drop rows where the field is NULL.

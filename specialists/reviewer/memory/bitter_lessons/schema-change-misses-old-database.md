role: reviewer
applies_when: A change adds a column, index or table, or a migration that depends on an earlier one.
does_not_apply_when: The change was exercised on a database created by the oldest release still in use.
status: hypothesis
weight: high
tags: db, migration, deploy

Start the new code on a database made by an older release, not on a fresh one: a create-if-missing statement does not add a column to an existing table. Include maintenance scripts that read the same table before the migration has run. Then make one migration fail and check that later ones do not run and are not recorded as applied, and that the next start resumes from the failed one.

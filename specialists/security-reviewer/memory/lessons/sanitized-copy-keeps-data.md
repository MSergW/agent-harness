role: security-reviewer
applies_when: A sanitized database copy, backup or development snapshot is produced or shared in a diagnostics bundle.
does_not_apply_when: The copy is generated from scratch.
status: confirmed
weight: high
tags: db, backup, privacy

List every attached database, side file and journal table. Inspect the bytes of the resulting files, not only queries: deleted rows persist without compaction. Search each file for phone numbers, e-mails and names, and check that sealed values cannot be opened with the copy's key.

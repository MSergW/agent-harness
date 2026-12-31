role: reviewer
applies_when: A record stores or copies the name or label of another record instead of its key.
does_not_apply_when: The stored value is a stable identifier resolved when read, or an intentional labelled snapshot.
status: confirmed
weight: normal
tags: db, identifiers, rename

Rename and then delete the referenced record. State what each stale copy does: shows the old name, matches the wrong record, orphans, or is silently skipped. Ask for a reference by key or a visible rename propagation.

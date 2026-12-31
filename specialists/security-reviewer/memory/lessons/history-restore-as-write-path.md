role: security-reviewer
applies_when: Records have version history with restore or rollback.
does_not_apply_when: Restore goes through the same handler and checks as a direct edit.
status: confirmed
weight: high
tags: rollback, access-control, state

Restore a version holding a protected field as a role that may not edit that field. Check the permission and the audit entry.

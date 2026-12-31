role: reviewer
applies_when: An error branch, rescue or deferred cleanup runs after several state changes.
does_not_apply_when: The operation is a single atomic write.
status: confirmed
weight: high
tags: rollback, state, error-handling

List each thing created, locked, written or reloaded before the failure. Check that rollback restores all of them to the previous value, not a default, and that derived reports reflect the restored state, not the rejected one. The error must say what could not be put back.

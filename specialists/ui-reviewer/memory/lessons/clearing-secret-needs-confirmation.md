role: ui-reviewer
applies_when: A field holds a saved password or token shown masked and has a clear or reset control.
does_not_apply_when: The value is not saved yet.
status: confirmed
weight: high
tags: ui, secrets, forms, ui-audit

Check that clearing a stored secret asks for confirmation the same way the interface confirms other deletions, and that a saved value is shown as a mask, not as explanatory text.

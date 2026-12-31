role: ui-reviewer
applies_when: A field has a length limit, or a dropdown or picker opens inside a dialog.
does_not_apply_when: The text is ASCII-only, or the dialog has no actions below the dropdown.
status: confirmed
weight: normal
tags: ui, dialogs, forms, ui-audit

Fill fields with non-Latin text up to the stated limit; byte-counted limits halve the capacity. Open each dropdown inside a dialog and check its list does not cover the dialog's action buttons.

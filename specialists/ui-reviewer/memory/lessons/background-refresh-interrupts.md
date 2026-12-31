role: ui-reviewer
applies_when: A page updates itself by polling or events while a person works on it.
does_not_apply_when: The page changes only on an explicit reload.
status: hypothesis
weight: high
tags: live-update, focus, menus, ui-sweep

Open a menu, then a dropdown, then start typing in a field, and each time wait through at least one full update. The layer must stay open, the text and the cursor must stay in place, and the focused control must keep focus. Scroll a list and select text, then wait again. Note the update interval you observed; a check shorter than it proves nothing.

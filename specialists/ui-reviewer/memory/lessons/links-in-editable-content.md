role: ui-reviewer
applies_when: A page renders user links inside a form or editor that can hold unsaved input.
does_not_apply_when: The page has no unsaved state and same-tab navigation is intended.
status: confirmed
weight: normal
tags: ui, forms, navigation, ui-audit

Click a link while edits are unsaved. If it opens in the same tab and the edits are lost, that is a finding. Links from user content should open in a new tab without access to the opener.

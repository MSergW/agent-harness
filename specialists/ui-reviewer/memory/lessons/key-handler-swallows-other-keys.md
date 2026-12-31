role: ui-reviewer
applies_when: A change adds a keyboard handler to a field, row or block.
does_not_apply_when: The handler acts only on its own keys and leaves every other event untouched, with a test for it.
status: hypothesis
weight: normal
tags: ui, keyboard, a11y, ui-verify

Press a letter, Tab, Shift+Tab, Escape and a browser shortcut while the element has focus. Look for a handler that returns the value of a condition: a false result cancels the default action of every key it did not match. Synthetic input that sets the value directly does not reveal this, so use real key presses.

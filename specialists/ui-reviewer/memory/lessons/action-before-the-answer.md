role: ui-reviewer
applies_when: A control starts a request, or uses data that a request is still loading.
does_not_apply_when: The control is disabled until the answer arrives, and this was confirmed with a delayed answer.
status: hypothesis
weight: normal
tags: ui, async, forms, ui-verify

Delay the answer, then act before it arrives. Double-click the button and count the requests. Change a filter and immediately print, export or open a row: the result must belong to the new filter, not to the previous data. Close the dialog while saving and see where the error appears. A fast local server hides all of these, so run the check with an added delay.

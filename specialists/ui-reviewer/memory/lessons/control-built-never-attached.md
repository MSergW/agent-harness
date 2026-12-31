role: ui-reviewer
applies_when: UI unit tests call builder functions and assert on returned elements.
does_not_apply_when: Tests mount the page and query the rendered document.
status: hypothesis
weight: normal
tags: ui, dom, tests, ui-verify

Confirm in the running page that every new control is present, visible and reachable. A builder test passes even when the element is never attached.

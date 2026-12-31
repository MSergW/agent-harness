role: ui-reviewer
applies_when: A change adds a class meant to override shared styles, or a shared stylesheet is updated.
does_not_apply_when: No other loaded rule sets that property on the element.
status: confirmed
weight: normal
tags: ui, css, verification, ui-verify

Check the computed style on the real page with every stylesheet loaded, after a cache-bypassing reload and after open or close animations end. Do not judge from the rule alone; specificity and load order often win.

role: ui-reviewer
applies_when: The page shows an absurd value, a shortcut seems dead, or a dialog ignores an outside click.
does_not_apply_when: Production data shows the same value, or no rule covers the behaviour and a real key press fails too.
status: confirmed
weight: normal
tags: ui, verification, edge-cases, ui-sweep

Report absurd numbers on copied or fake data as a possible data artefact. Retry a shortcut with a real key press and the platform modifier before reporting it. Check local rules before calling an outside click that keeps the dialog a defect.

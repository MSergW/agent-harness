role: reviewer
applies_when: A report line, a status or a follow-up decision depends on whether a conditional step succeeded.
does_not_apply_when: The step has no condition and can never be skipped.
status: confirmed
weight: critical
tags: ci, verification, reporting

Trace the state where the whole conditional block is skipped, and the state where an earlier prerequisite failed. Many runners count a skipped step as succeeded, so every report line and decision needs its own skipped branch. A message that promises a later action or blames a cause must hold in both states.

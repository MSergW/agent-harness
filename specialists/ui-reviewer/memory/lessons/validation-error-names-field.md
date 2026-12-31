role: ui-reviewer
applies_when: A form or run refuses input with an error message.
does_not_apply_when: Only one field can fail.
status: confirmed
weight: high
tags: ui, forms, validation, ui-audit

Trigger one invalid field and check that the message names that field and its own rule. A message that lists every rule, including conditions already met, is a finding.

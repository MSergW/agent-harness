role: plan-critic
applies_when: A plan offers clearing a stored secret or optional field.
does_not_apply_when: The API has an explicit clear operation.
status: confirmed
weight: normal
tags: secrets, forms, api

Check whether the API treats an empty value as keep. If it does, clearing cannot be expressed; the plan needs an explicit clear operation or must drop the control.

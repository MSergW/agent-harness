role: plan-critic
applies_when: A plan suppresses alerts of dependent hosts or services while their gateway, host or other root is down.
does_not_apply_when: The check of the root always finishes before any dependent alert can open.
status: hypothesis
weight: normal
tags: monitoring, alerts, dependencies

Order the events both ways. On failure the dependent check may finish first, so its alert needs a short wait in which the root can cancel it. On recovery the released signals must be checked again before they open an alert. The wait must be longer than the root's detection time and visible to the operator. The root itself must not wait.

role: security-reviewer
applies_when: A forced state such as password change, suspension or read-only lock is enforced by HTTP method.
does_not_apply_when: The gate is an allow list of routes.
status: confirmed
weight: high
tags: auth, http, access-control

Call read endpoints while the state is active. Under a forced password change everything except the change screen must refuse.

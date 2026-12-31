role: reviewer
applies_when: A change adds or edits UI tests.
does_not_apply_when: The exact text is the contract under test, such as a formatter, a message template, a security warning or the absence of a secret.
status: confirmed
weight: normal
tags: ui, tests, a11y

Flag tests that find controls or decide pass and fail by visible caption. Ask for role, accessible name or a data hook instead, and for layout assertions such as text staying inside its container.

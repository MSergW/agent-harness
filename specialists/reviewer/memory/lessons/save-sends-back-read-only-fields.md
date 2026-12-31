role: reviewer
applies_when: A form loads an object, edits part of it and sends the object back, and the server rejects unknown or read-only fields.
does_not_apply_when: The client builds the request from an explicit list of editable fields.
status: hypothesis
weight: normal
tags: forms, api, validation

When a response gains a field, save the form unchanged against the real handler. The request must contain only editable fields. A client test with a permissive fake does not catch this, so ask for one that uses the server's own decoder or its list of accepted fields.

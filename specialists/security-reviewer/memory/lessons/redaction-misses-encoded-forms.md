role: security-reviewer
applies_when: Output or logs are masked by matching secret values.
does_not_apply_when: Secrets never reach the output stream.
status: confirmed
weight: high
tags: redaction, secrets, logging

Check masking against JSON-escaped, URL-encoded and base64 forms, against variables with password-like names, and against a secret cut at a buffer boundary. Masking must run before truncation.

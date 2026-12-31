role: security-reviewer
applies_when: A token or signature from a request is compared with a constant-time function.
does_not_apply_when: Both sides are converted to bytes or hashed before the comparison.
status: hypothesis
weight: normal
tags: auth, errors, api

Send a credential header with a byte above 0x7F. In Python, compare_digest raises TypeError for non-ASCII strings, so the caller gets 500 where 401 is due, and failed-login counters and alerts may miss the attempt. Require comparison of bytes and a test on every entry point that checks a credential.

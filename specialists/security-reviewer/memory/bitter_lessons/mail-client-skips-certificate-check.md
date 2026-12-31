role: security-reviewer
applies_when: A program connects to a mail server or another TLS service through a client library and sends a password or token.
does_not_apply_when: A test in the same change proves that an untrusted certificate is refused.
status: hypothesis
weight: high
tags: tls, mail, credentials

Check what the library does when no TLS context is given: Python smtplib and imaplib then accept any certificate. Require an explicit verifying context, with an optional custom CA. Ask for two tests: a self-signed server without its CA is refused, and a server that does not offer STARTTLS never receives the login. A successful delivery to a test server proves nothing about verification.

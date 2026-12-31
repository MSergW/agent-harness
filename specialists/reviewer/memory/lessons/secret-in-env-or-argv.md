role: reviewer
applies_when: A privileged command or automation task receives a password or token.
does_not_apply_when: The secret goes through a private file or stdin, and every task handling it hides its logging.
status: confirmed
weight: high
tags: secrets, cli, security

Check that the secret is not in argv or in an environment the privilege tool records or the process list shows. Do not rely on redaction by variable name. A temporary secret file must be private and removed on every path, including failure.

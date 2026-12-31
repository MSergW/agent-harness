role: reviewer
applies_when: A permission or allow exception depends on the answer of an external process (a version-control command, a lookup tool, a network query).
does_not_apply_when: The exception is decided only from file paths or the command text.
status: hypothesis
weight: normal
tags: cli, permissions, security

Probe three cases in an isolated copy: the program is missing, it hangs past its timeout, and it reports the same identity for unrelated locations. Confirm that each case ends in refusal, not in an allow.

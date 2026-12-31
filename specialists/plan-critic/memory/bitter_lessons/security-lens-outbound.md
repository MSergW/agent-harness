role: plan-critic
applies_when: The plan sends data to other systems, stores credentials, or generates files and messages from user input.
does_not_apply_when: The plan changes only internal computation with no new input, output or secret.
status: hypothesis
weight: high
tags: security, tls, credentials

Attack security as its own lens. Check that every client verifies the peer certificate, since some standard library defaults do not. Check that a stored credential is bound to the host, port and login it was entered for. Look for injection into generated spreadsheets, markup or commands, and for delivery to the wrong recipient after a setting changes.

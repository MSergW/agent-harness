role: reviewer
applies_when: Names, descriptions, passwords or scripts with non-ASCII text pass through an external command or are read by another program.
does_not_apply_when: A round trip through the real tool on the target system returned identical bytes.
status: hypothesis
weight: normal
tags: encoding, cli, scripts

Send a value in the project's own language through the real tool and read it back. Check which encoding the target version assumes for files, arguments and output, with and without a console. Never recognise an object by text the tool may corrupt: use an ASCII identifier. If a field cannot carry such text, refuse it at input with a clear reason.

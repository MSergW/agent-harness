role: security-reviewer
applies_when: Text from a form, record or chat is passed to a tool that evaluates templates or expressions, such as an automation runner, a report engine or a shell.
does_not_apply_when: The value is passed as data that the tool is documented not to evaluate, and a test proves it.
status: hypothesis
weight: high
tags: injection, templates, automation

Put a harmless expression of that engine, such as arithmetic in its delimiters, into every free-text field and look for the computed result. Follow the value through inventories, variables, file names and messages: each layer may evaluate again. Escaping for one layer does not protect the next. Prefer marking the value as raw data over filtering characters. Also check that input cannot override the tool's reserved variables, such as the connection address.

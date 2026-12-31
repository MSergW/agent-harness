role: reviewer
applies_when: A pattern, reserved list or ours-set decides which accounts, units or hosts the system will create, manage, ban or skip.
does_not_apply_when: The names come only from a closed internal list.
status: confirmed
weight: normal
tags: validation, accounts, regex

Run the check, not only read it, on root, daemon, bin, nobody, a web server account, a database account, a name with a trailing dash, and a name equal to a server or service account. For each name that passes, say what the system would then manage or remove.

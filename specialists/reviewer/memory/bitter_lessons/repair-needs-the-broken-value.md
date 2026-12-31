role: reviewer
applies_when: A page, command or save reads a stored value that may be damaged or no longer decrypt, such as a secret after its key changed.
does_not_apply_when: The value can always be rebuilt without a person, or the repair path never reads the old one.
status: hypothesis
weight: high
tags: secrets, state, error-handling

Break the stored value on purpose, then try to repair it through the normal interface. Typing a new secret must not require decrypting the old one, for example only to record in a journal whether it changed. The settings page must still open and mark that one value as unreadable instead of failing as a whole. Check the command line tool too, because it often shares the same save function.

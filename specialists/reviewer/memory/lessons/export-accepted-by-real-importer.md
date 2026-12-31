role: reviewer
applies_when: The feature produces a file for a third-party application to import.
does_not_apply_when: The only consumer is the project's own tested parser.
status: confirmed
weight: normal
tags: export, files, compatibility, acceptance

Load the file into the real target application with its own import. Check encoding with and without a byte-order mark, that a second import creates no duplicates, how names that collide with existing entries are handled, and that nesting survives. Format validity alone is not acceptance.

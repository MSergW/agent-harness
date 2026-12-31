role: security-reviewer
applies_when: A hash or fingerprint is computed over text that contains a password or token, to detect changes, and is stored or logged.
does_not_apply_when: The secret is masked before hashing, or the hash is keyed with a secret stored elsewhere.
status: hypothesis
weight: normal
tags: secrets, hashing, logging

A plain hash of a configuration file lets anyone who reads the database or the log test password guesses offline, because the rest of the text is usually known. A shortened hash in a log line is enough to confirm a guess. Require a keyed hash, or a hash of the text with the secret replaced by its encrypted form. Check that a changed secret still changes the fingerprint. Random tokens of full length are not affected.

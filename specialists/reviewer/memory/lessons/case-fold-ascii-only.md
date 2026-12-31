role: reviewer
applies_when: Uniqueness or matching of human names is case-insensitive through collation or lowercasing.
does_not_apply_when: Values are limited to ASCII by validation.
status: confirmed
weight: normal
tags: unicode, db, validation, audit

Try the same name in two cases in a non-Latin script. Many built-in collations fold only ASCII. Check both the database constraint and the application's own comparison.

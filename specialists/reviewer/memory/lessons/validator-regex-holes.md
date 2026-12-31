role: reviewer
applies_when: A change adds or edits a pattern that validates external input before it reaches config, shell, units or queries.
does_not_apply_when: The input is validated by a typed parser, not by a pattern.
status: confirmed
weight: high
tags: regex, validation, security

Probe the pattern with a trailing newline (end-of-line versus end-of-string anchors), an embedded CR or LF, another control character, an empty value and an over-long value. Check that alternatives are grouped under the anchors. Each accepted probe is a finding when the value is written into a generated file or command.

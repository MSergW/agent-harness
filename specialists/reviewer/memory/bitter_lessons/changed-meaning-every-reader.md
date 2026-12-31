role: reviewer
applies_when: The change alters what a stored or derived value means or when it is written, or widens what a setting accepts.
does_not_apply_when: The value is new, or it has a single writer and a single reader, both in the diff.
status: hypothesis
weight: high
tags: state, compatibility, settings

List every reader and writer of the value, including files the diff does not touch: other checks, list ordering, paging, retention, the user interface and clients. Each must use the new meaning at the boundary. For a setting, every consumer must handle every value the validator now accepts.

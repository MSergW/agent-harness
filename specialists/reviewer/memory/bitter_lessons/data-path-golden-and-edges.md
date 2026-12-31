role: reviewer
applies_when: The change touches parsing, number or unit normalisation, extraction, or gates a corrective retry behind a confidence check.
does_not_apply_when: The value is only displayed and never stored, compared or reused.
status: hypothesis
weight: high
tags: parsing, tests, edge-cases

Run the reference or end-to-end suite that the default check filters out, and compare with the previous commit. Probe the old and new code with edge strings: leading and trailing separators, thousands and decimal separators together, a bare leading decimal point, a trailing period after a unit, a negative value. A confident wrong number is worse than an empty one.

role: reviewer
applies_when: Code selects items by a type or kind field to build a list that enables a feature.
does_not_apply_when: Every possible value is handled explicitly or rejected loudly.
status: confirmed
weight: normal
tags: filtering, enums, logic

List all values the source data can hold, with real data counts, and check what each yields. An unhandled value that gives an empty list silently disables the feature.

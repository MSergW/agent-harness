role: reviewer
applies_when: A regex or escape passes through another engine or templating layer, or drives an edit-in-place or a filter.
does_not_apply_when: The pattern runs in the same engine as its test with no intermediate layer.
status: confirmed
weight: high
tags: regex, templates, escaping

Run the pattern in the real engine, through every layer it passes, on one sample that must match and one that must not. Check character classes and escapes of that engine and what the tool strips before matching. An edit-in-place or filter that matches nothing must fail the run, not report success.

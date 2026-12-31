role: reviewer
applies_when: A change runs an external command or a multi-step job and shows its failure to a person.
does_not_apply_when: The shown text was checked for each failure class and names the real cause.
status: hypothesis
weight: high
tags: errors, reporting, automation

Force one failure of each kind and read what the operator sees. Check which stream carries the reason: under a terminal the error stream merges into the output. In a loop take the message of the failed item, not the summary. Check the exit code before parsing the output, or the parser error replaces the cause. If the output is hidden to protect a secret, a safe reason must still be shown.

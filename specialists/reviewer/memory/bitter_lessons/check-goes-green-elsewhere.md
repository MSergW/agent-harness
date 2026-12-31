role: reviewer
applies_when: A change adds or edits a check script that searches text, or a check runs on more than one system or shell environment.
does_not_apply_when: The script fails loudly on a tool error and a planted violation was caught in every environment where it runs.
status: hypothesis
weight: high
tags: ci, shell, locale

Plant one violation and run the check in each environment: the owner's terminal, the agent's shell with LC_ALL=C, and CI. It must go red in all of them. Then make the search tool itself fail: an error exit must fail the check, not count as no matches. Look for a discarded error stream, a fallback to true, and a pipeline whose early exit is mistaken for a result.

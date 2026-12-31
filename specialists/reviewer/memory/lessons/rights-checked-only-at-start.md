role: reviewer
applies_when: A person starts work that waits in a queue, runs in the background or has several steps.
does_not_apply_when: The work is one short action performed in the same request as the check.
status: hypothesis
weight: high
tags: permissions, queue, jobs

Start the work, then remove the right or disable the account while it waits, and again between two steps. The next step must not begin, and the record must say why and what was already done. Check retries and scheduled repeats too. A step already running need not be interrupted unless the requirement says so.

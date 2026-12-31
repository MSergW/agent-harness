role: plan-critic
applies_when: A plan puts a growing store, such as logs, metrics or files, on the host or disk of the service that runs operations.
does_not_apply_when: The store has hard retention and quotas and is monitored, or lives on its own volume.
status: confirmed
weight: high
tags: storage, quotas, ops

Estimate growth from current numbers. Name what fails first when the disk fills: jobs, deploys, the database. Prefer a separate host or volume, and ask for free-space preconditions on maintenance jobs.

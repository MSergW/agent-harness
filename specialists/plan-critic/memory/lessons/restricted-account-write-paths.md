role: plan-critic
applies_when: A service or CI runner is installed under a restricted account.
does_not_apply_when: The workload never writes outside its own work folder.
status: confirmed
weight: normal
tags: permissions, ci, filesystem

List the paths its jobs write to, such as tool caches, installers and temp, and check each is writable or redirected. Check that per-run temporary folders are removed whole on every exit path.

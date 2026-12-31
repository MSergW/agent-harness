role: security-reviewer
applies_when: Several audit groups or passes cover overlapping code and their results are merged.
does_not_apply_when: There is one pass.
status: confirmed
weight: normal
tags: audit, merge, process

Before merging, find one group's checked-clean that contradicts another group's finding on the same route or setting. Resolve it in verify with the cited code, not the reasoning. Never keep both claims.

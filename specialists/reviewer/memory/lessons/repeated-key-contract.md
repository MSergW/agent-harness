role: reviewer
applies_when: Ordered rows can repeat a key and the output contract retains every occurrence or selects the earliest occurrence for that key.
does_not_apply_when: Every row contributes to an explicitly specified aggregate, or the contract explicitly selects the latest occurrence.
status: hypothesis
weight: normal
tags: ordering, data, contract

Trace two rows with the same key and different values through the change. Compare the result with the retention or selection rule. A plain replacement of an earlier value can discard rows that the result must retain or reverse an earliest-occurrence rule.

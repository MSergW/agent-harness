role: plan-critic
applies_when: Work can be restarted, reassigned or submitted again, and a newer request may finish before a stale response arrives.
does_not_apply_when: The receiver rejects any result whose attempt is not the current one, in the same atomic write that stores the result.
status: hypothesis
weight: high
tags: concurrency, retry, state

Order the events so that the old attempt answers after the new one. Check that its result, files, status and usage counters cannot replace the newer ones. Each report needs an attempt number compared inside the update condition, not in an earlier read. Follow the result to the systems that receive it: they need the same current-attempt rule, because deliveries can arrive out of order.

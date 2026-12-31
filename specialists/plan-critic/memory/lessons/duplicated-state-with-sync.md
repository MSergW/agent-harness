role: plan-critic
applies_when: A design keeps the same certificate, secret, list or other state in two or more places with sync or independent expiry.
does_not_apply_when: There is one authoritative copy and other places read it live or pass it through.
status: confirmed
weight: high
tags: state, sync, secrets

For each duplicated item, describe what happens when one sync fails or one copy expires first: which path breaks and who notices. Prefer one copy, for example pass-through instead of a second termination. Count each new hop or hook as an added failure point.

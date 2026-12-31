role: plan-critic
applies_when: A plan protects a risky change with an automatic rollback, such as a timer that restores access settings unless the operator confirms.
does_not_apply_when: A step lets the rollback fire on a test target and verifies the restored state.
status: hypothesis
weight: high
tags: rollback, access, ops

Ask which step lets the safety net fire. A run that ends in success never executes it, so its errors stay hidden until the operator is locked out. Require one run without the confirmation on each supported system version: the old state must return and access must work. Then run it a second time, since a failed earlier attempt can block the timer's name. Until that evidence exists, plan a separate way in.

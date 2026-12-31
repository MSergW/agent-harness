role: plan-critic
applies_when: Failed deliveries or calls are retried a fixed number of times and then marked dead.
does_not_apply_when: The loss of an item after the last attempt is acceptable and documented.
status: hypothesis
weight: high
tags: retry, delivery, ops

Add up the delays: how long does the item stay alive? Compare that with a realistic outage of the receiver, such as a night, a weekend or a certificate problem. Prefer a limit by age with a capped delay. Then check the consequences: how the queue behaves with a receiver that is down for days, whether it holds back other receivers, and how a person sees and resends dead items.

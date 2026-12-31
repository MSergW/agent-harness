role: reviewer
applies_when: An action reports success but its effect is applied somewhere else: another process, a file, a remote host.
does_not_apply_when: The page shows state read back from the target after the action.
status: hypothesis
weight: normal
tags: async, side-effects, verification, acceptance

After the action observe the target state itself: access restored, file replaced, record changed. Repeat once to check it does not work only on a later try.

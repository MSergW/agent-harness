role: reviewer
applies_when: A service waits for background work on shutdown, or a thread enforces a time limit on native code.
does_not_apply_when: The wait has a limit below the supervisor stop timeout, and the limited work runs in a process that can be killed from outside.
status: hypothesis
weight: high
tags: shutdown, timeouts, processes, audit

Hang one background task and stop the service. Every wait must be bounded, with the total below the stop timeout of the supervisor, and hung tasks must be named in the log. For a time limit on native code, block inside the native call without releasing the interpreter lock: a watchdog thread in the same process never wakes up. Put the work in a child process that the parent can kill. Check that the killed job gets a final state and is not retried forever.

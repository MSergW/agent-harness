role: reviewer
applies_when: Background work writes its outcome or sends an alert, and its context is cancelled when the service stops or the task ends.
does_not_apply_when: Cancellation is told apart from failure, and the final write and the alert run on their own bounded context.
status: hypothesis
weight: high
tags: shutdown, state, retry

Stop the service in the middle of the operation and read what was stored. A cancelled context must not become a permanent "failed" that the next start refuses to retry. Check every wait and external call on the path, since each returns the same cancellation error. Then follow the alert: if it uses the context of the task, it is cancelled together with the task and nobody learns about a real failure. Ask for a test that cancels mid-way, starts again and expects the work to resume.

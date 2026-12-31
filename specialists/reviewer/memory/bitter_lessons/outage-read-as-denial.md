role: reviewer
applies_when: Code decides from a lookup whether a session, right or membership still exists, and the lookup itself can fail.
does_not_apply_when: The lookup returns failure and absence as distinct results, and tests cover both.
status: hypothesis
weight: high
tags: auth, sessions, error-handling

Make the lookup fail with a timeout, a locked database and a malformed answer. None of them may be reported as signed out, revoked or not a member. The request should be refused as a temporary error with nothing deleted, and the person's unfinished work kept. Then check the opposite: a real revocation must still end access at once. Look for one branch that handles both an error and an empty result.

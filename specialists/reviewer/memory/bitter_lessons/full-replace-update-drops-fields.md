role: reviewer
applies_when: A change updates a record in an external service by sending the whole object (replace or PUT).
does_not_apply_when: The service documents a partial update for this call, or the change was exercised against the deployed server version.
status: confirmed
weight: critical
tags: api, put, data-loss

Check that the payload keeps every field the server returned, including fields the client does not model. Compare it with the schema of the server version in use, not the fake. Without a round trip against the real version, record the update path as unverified.

role: reviewer
applies_when: Code interprets an external task or API status, including when a provider returns both an error and a result.
does_not_apply_when: The contract documents exactly the values handled.
status: confirmed
weight: normal
tags: api, status, error-handling

Look up every documented status, including done with warnings and error text. Check that each is handled on purpose and that an unknown value is reported, not swallowed or treated as success.

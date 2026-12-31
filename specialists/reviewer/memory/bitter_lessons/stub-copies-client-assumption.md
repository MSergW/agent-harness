role: reviewer
applies_when: Client or integration tests replace a server, API or CLI with a stub or fake.
does_not_apply_when: The stub is generated from the server's schema or a recorded real response with the same version and flags.
status: confirmed
weight: high
tags: tests, mocks, api

Compare the stub's shape with the real serialization, including flattened or embedded structures and wrapper keys. Check that a fake applies the same filters, keys and error responses as the real system. Ask for one assertion that fails on the old code; a permissive fake that accepts anything cannot catch the bug.

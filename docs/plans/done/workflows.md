# Planning and reviewing changes

The goal was to let the developer see what an agent will do before it starts a costly review.

- [x] Separate the initial critique of an idea from the critique of implementation steps. The initial reviewer receives the user's goal and available evidence.
- [x] Expose the client, work level and feature settings through [route](../../../tools/route.py). Keep model selection advisory so the client can disclose unavailable options.
- [x] Review deep plans through data, operations, user and security perspectives. The judge groups existing findings and preserves their source numbers.
- [x] Preserve project checks and approval rules. Run independent review before the final test suite.

[Coordination tests](../../../tests/test_coordination.py) exercise routing and profile generation. They cannot establish that a live client followed every instruction.

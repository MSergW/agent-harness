role: reviewer
applies_when: Code parses the output of an external command or service and tests use hand-written fixtures.
does_not_apply_when: The fixtures were recorded from the real tool with the same flags and version, and the test says so.
status: confirmed
weight: high
tags: tests, fixtures, cli

Check that each fixture matches what the real command prints with the exact flags in the code, such as flat versus tree output, headers and locale. Ask for one recorded sample before approving. A fixture written from documentation proves only that the parser reads the documentation.

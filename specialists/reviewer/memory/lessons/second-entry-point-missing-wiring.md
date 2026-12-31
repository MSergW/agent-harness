role: reviewer
applies_when: The same store or service is built in more than one entry point, such as a web process, a worker and a CLI.
does_not_apply_when: All entry points build it through one constructor that sets every dependency.
status: confirmed
weight: high
tags: architecture, cli, wiring, audit

List the dependencies the main entry point wires. Check that every other entry point sets them too. An unset optional dependency often yields empty results rather than an error.

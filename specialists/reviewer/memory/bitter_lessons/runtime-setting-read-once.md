role: reviewer
applies_when: A setting or secret can be edited at runtime and a long-lived client or connection is built from it.
does_not_apply_when: The setting is documented as needing a restart and the interface says so.
status: confirmed
weight: critical
tags: config, secrets, lifecycle, audit

For each runtime-editable setting, trace every process that consumes it and when it reads the value again. A client built once at start keeps the old value until restart. Check that the interface says so, or that a change reaches every process.

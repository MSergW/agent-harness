role: plan-critic
applies_when: A plan changes a log text, a response code, a log path or a service name on a host where a tool acts on log lines, such as an automatic ban.
does_not_apply_when: The plan lists the tools that read the line and changes them in the same step, with a test on real lines.
status: hypothesis
weight: high
tags: logging, security, compatibility

Ask who parses this line outside the code. A renamed service or path can point the ban tool at a different log, where ordinary client errors look like failed logins and ban a legitimate system. A changed text silently switches the protection off. Require the filter to change in the same step, a test that runs it on lines produced by the code, both matching and not matching, and a trusted list for known integrations.

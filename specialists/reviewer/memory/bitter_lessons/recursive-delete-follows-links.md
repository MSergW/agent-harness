role: reviewer
applies_when: A change measures, cleans or deletes a directory tree recursively.
does_not_apply_when: The tool is documented not to enter links on the versions in use, and a test proves it.
status: hypothesis
weight: high
tags: files, cleanup, data-loss

Put a symbolic link, and on Windows a junction, inside the cleaned folder, pointing to a folder outside it with a marker file. The marker must survive, and its size must not count in the estimate. The link itself may be removed only as a link. Check the exact tool version: older shells follow links in recursive mode. A link that cannot be removed must stop that branch rather than fall through to its contents.

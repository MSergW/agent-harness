role: security-reviewer
applies_when: A script writes a backup, release archive, key or other file that contains secrets.
does_not_apply_when: The file is created inside a directory that only its owner can enter, and is removed on every exit path.
status: hypothesis
weight: high
tags: secrets, files, deploy

Check the mode at the first byte, not at the end: a module that sets the mode after writing leaves a window. Require a private directory or a restrictive umask before creation. Fail the script in the middle and list what remains, on both the local and the remote side. A partial file must not carry the final name. When one script has the defect, check every other script that writes the same kind of file.

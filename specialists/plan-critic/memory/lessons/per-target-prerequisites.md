role: plan-critic
applies_when: A plan assumes the controller reaches every target, or that a binary, package, file or log format exists on each target.
does_not_apply_when: An early step verifies these per target.
status: confirmed
weight: normal
tags: ops, deploy, compatibility

For each target class check the network path, the key types the client library supports, required binaries on each OS image, installers in the distribution folder, and that globs and filters match real file names and lines.

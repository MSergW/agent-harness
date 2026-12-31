role: plan-critic
applies_when: Parts of a release ship separately, such as assets and binary, content and code, or templates and reader.
does_not_apply_when: Everything deploys atomically.
status: confirmed
weight: high
tags: release, versioning, deploy

Walk both orders: new content with the old reader, and old content with the new reader. Name what fails, who notices and how it is rolled back.

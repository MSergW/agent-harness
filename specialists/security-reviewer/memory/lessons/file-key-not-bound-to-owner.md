role: security-reviewer
applies_when: A file or object is read, linked or deleted by a key, path or name that comes from a request or a message from another component.
does_not_apply_when: The key is looked up from a record already checked to belong to the caller and is never taken from input.
status: hypothesis
weight: high
tags: access, storage, files

Being signed in is not enough. Check that the key belongs to the record the caller may see, on every read, link and delete path. Try the key of another owner, a prefix that merely starts with the right identifier, and a key with parent-directory segments. The comparison must run on the normalized key and include the separator after the owner prefix.

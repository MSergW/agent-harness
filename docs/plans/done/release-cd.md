# Release automation

Base 9dbea77. Clean working tree and harness fingerprint 3b2f257cd1bc572d.

The tag workflow tests all platforms but publication is manual. Reuse its matrix. New version tags should publish a GitHub Release only when every check succeeds. Manual dispatch remains test-only.

1. [standard] Validate VERSION and the exact nonempty changelog section in the tested revision. Use the same parser for offline preview and releases. Keep Markdown links usable outside the repository.
2. [deep] Give only the dependent tag job write access to contents. Reject moved tags, preserve existing releases and avoid marking older versions latest. A skipped release must not suppress a retry for an unavailable runner.
3. [standard] Test failure paths and sample notes offline. Check manual dispatch on the task branch before merging, then remove the merged task branch. No new tag or live publication during setup.

Independent code and security review precede the commit. Roll back by removing the publication job for future tags. Treat published version tags as immutable.

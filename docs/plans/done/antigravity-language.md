# Antigravity sandbox access

Base 76d4d0c. Goal: make installed language preferences and CLI readable in Antigravity without extra launch flags. No new privileges for other clients or changes to project hooks.

## Decision and proof

- On macOS agy 1.6.7 returned {} and without an added workspace blocked the launcher. Four absolute read_file entries under userSettings.globalPermissionGrants.allow fixed both in a fresh sandbox. Other OS permission syntax remains unverified. Target the managed macOS installation with that schema.
- Editing the profile generator alone would affect scratch homes. Use tools/bootstrap.py under the maintenance lock. Only explicit install or add selecting antigravity (including all) can add grants. Never silently restore revoked rules on update or add of another client. Document repair via managed ah install --clients antigravity including after an old updater.
- Preview missing rules. Merge only read access for default language (may be absent), installed bin, core, VERSION. Preserve unrelated data and existing permissions. Do not follow redirected paths, widen to parent, copy user config to journal, print values, accept ambiguous JSON or overwrite observed concurrent changes. Close clients first. Use existing installer validation and directory binding. After successful profile transaction publish one atomic settings change. Distinguish partial success with nonzero diagnostic and retry instructions. Document removal of only added rules.
- Prove via disposable home bootstrap, repeat, malformed/redirected settings, failures, unaffected clients and fresh session. No live account changes.

The plan review identified a stale write during the temporary file flush and a directory at the language path that could expand the grant. Validate the settings and rule targets again before publication. Reject ambiguous path syntax and invalid list elements. For a pinned checkout and interruptions between profile and settings publication, test retry with the current archive.

## Work

- [x] 1. [deep] Implement in bootstrap and its bundled helpers as needed, offline installer regression tests, CLI and user docs. Verify targeted tests, isolated client discovery and make check. Independent ah-reviewer and ah-security-reviewer before commit.

## Verification

A standalone archive built from the original installer left the disposable home without a config file. The revised archive previewed and installed exactly four rules against the same local release fixture. Creating the language file afterwards produced the expected nonempty preferences from the installed CLI. Each rule matched the configuration of a successful sandboxed agy 1.6.7 request after substituting the home directory. That request ran both commands without an extra workspace. The separate clean-home client retained the rules but required authentication before a model turn. No credentials were copied.

Seven targeted tests passed on macOS. The security review exposed a group change on file replacement. The installer now checks the owner, group and extended ACL before writing. Independent diff and security reviews passed. A separate diff review prompted clearer reporting of planned changes and recovery limits.

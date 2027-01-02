# Agent Harness command reference

[English](../README.md) · [Українська](../README.uk.md)

Run project commands from the root of the project you want to inspect. Set `AH` to the launcher in your checkout. The installer leaves your shell's `PATH` unchanged.

```bash
AH="$HOME/.local/share/agent-harness/bin/ah"
"$AH" --version
"$AH" --help
```

## Windows

Use a local NTFS checkout with Git for Windows and CPython 3.13+ on PATH. Open a fresh terminal after installation. Git Bash uses the Bash launcher and the `python` command for the bootstrap. In PowerShell replace `"$AH"` with `& $AH` after setting the launcher path.

```powershell
$AH_ROOT = Join-Path $HOME ".local/share/agent-harness"
$AH = Join-Path $AH_ROOT "bin/ah.ps1"
& $AH route codex deep
& $AH cards reviewer "empty result" --compact --no-log
```

If execution policy blocks scripts, keep it in place. Run `python.exe -I -B -X utf8 "$AH_ROOT/bin/ah.py" --version` with the checkout path from the README and substitute any command for `--version`.

- Without symlink privilege, the installer creates a directory junction. No elevation or Developer Mode is needed. Avoid dollar signs, backticks, percent signs and exclamation marks in the checkout and Python paths because shells expand them differently.
- Reinstall project hooks after moving Python or the checkout. Windows hooks pin the interpreter used for installation. The optional guard recognizes common PowerShell commands and paths. It is a heuristic and cannot cover arbitrary scripts or clients that omit tool events.
- Use native provider executables or standard npm shims with Node.js on PATH. Custom batch wrappers are unsupported. For text input with complex quoting use a UTF-8 file and `--brief FILE`.
- History and temporary review material require local storage with Windows access control. Use a fresh private directory owned by your account. Access grants may include your account, SYSTEM and Administrators. Avoid junctions in private paths.

## Installation

Use the [standalone bootstrap](../README.md#install) for a fresh installation. It puts a detached checkout at `~/.local/share/agent-harness` and creates the skill link and three generated `ah-*` profiles for each selected client. The private sibling directory `~/.local/share/.agent-harness` holds the managed client records and recovery data. Keep both paths in place. If the checkout path is already occupied by an older layout, see the [migration runbook](#migrate-a-versioned-installation).

For a reproducible bootstrap, select the exact [release](https://github.com/MSergW/agent-harness/releases) that provided the updater, download its `ah-bootstrap.pyz` asset and verify the SHA-256 printed on that same release. The archive is a standard ZIP of Python sources. List its contents with `python3 -I -m zipfile -l ./ah-bootstrap.pyz`. Keep the verified file outside the managed checkout. Its version can differ from the version you install.

To add a client to the managed installation, close the clients and run from outside the managed checkout. Preview `"$AH" install --clients claude --dry-run`. After checking the paths, run `"$AH" install --clients claude`. If you pinned a release that predates the updater, use `python3 -I -B -X utf8 ./ah-bootstrap.pyz add --clients claude` from the saved archive's directory, first with `--dry-run`. The archive records the client addition for subsequent updates. Open a [fresh session](../README.md#check-the-installation) to check discovery.

| Client | Skill link | Profile directory | Optional project hooks |
|---|---|---|---|
| `codex` | `~/.agents/skills/agent-harness` | `~/.codex/agents` | `.codex/hooks.json` |
| `claude` | `~/.claude/skills/agent-harness` | `~/.claude/agents` | `.claude/settings.local.json` |
| `antigravity` | `~/.gemini/config/skills/agent-harness` | `~/.gemini/config/agents` | `.agents/hooks.json` |

`CODEX_HOME` changes the Codex profile directory. `CLAUDE_CONFIG_DIR` changes both Claude directories. Use the same resolved client directories during installation, client additions and updates. The managed commands stop if recorded client paths, links or profiles have changed.

### Antigravity on macOS

Close Antigravity before installing or adding it. Selecting `antigravity` or `all` in the managed installer adds missing `read_file` rules to `userSettings.globalPermissionGrants.allow` in `~/.gemini/config/config.json`. These rules apply across projects. Preview the missing rules before applying. Keep the default language path absent or use a regular file without links. The installer refuses redirected paths, malformed settings, extended ACLs on the settings file or its directory, and ownership or group changes. If you manage these permissions separately, review the four paths below with your administrator.

- `~/.local/share/agent-harness/bin`, `core` and `VERSION` let the sandbox run the launcher, load procedures and report the version.
- `~/.config/agent-harness/language` lets the client read [language preferences](language.md) even if you create the file later. Other files in that directory stay outside the grant.

Updates, adding another client and development installs leave these permissions alone. To repair an existing installation after upgrading from 2.8.0, run the following from outside the managed checkout. Use a current [verified bootstrap archive](../README.md#install) if the installed version predates this feature.

```bash
"$AH" install --clients antigravity --dry-run
"$AH" install --clients antigravity

# Alternatively, from the directory containing the current archive
python3 -I -B -X utf8 ./ah-bootstrap.pyz add --clients antigravity --dry-run
python3 -I -B -X utf8 ./ah-bootstrap.pyz add --clients antigravity
```

When rules are missing, the installer replaces the settings file. It preserves JSON values and file mode. Formatting can change and custom extended attributes are not copied. If you rely on those attributes, back up the file and restore them after installation.

The installer commits profiles before it writes the settings. The initial list shows planned changes. Wait for the confirmation and a successful exit. A forced stop during the write can leave a temporary copy in `~/.gemini/config`. Treat it as private and verify ownership before removing it. After an interruption, complete [recovery](#update-and-recovery) and repeat the add command if the rules are missing. If settings changed during installation, close the client and review the new preview first. To revoke access, remove only the rules added by this installation. Explicitly adding Antigravity again restores missing rules.

In a fresh sandboxed session, ask Antigravity to run `~/.local/share/agent-harness/bin/ah --version` and `~/.local/share/agent-harness/bin/ah language`. Compare both outputs with your terminal. An empty object is expected if you have no language preferences.

### Test a development checkout

From the development checkout root, use `--target-home` to test with a disposable home. The paths in the table resolve under that home. In PowerShell use `& ./bin/ah.ps1` and set `$trial = Join-Path $env:TEMP ([guid]::NewGuid().ToString())`.

```bash
trial="$(mktemp -d)"
./bin/ah install --clients codex,claude --target-home "$trial" --dry-run
./bin/ah install --clients codex,claude --target-home "$trial"
```

`--target-home` and `--force` are available through the development installer. It reports **SKIP** when a destination conflicts and may install only some profiles. `--force` can overwrite custom profiles and replace links. Use a disposable home for those tests.

## Update and recovery

Close active clients and run from outside the managed checkout. Preview the old and new versions and affected paths before applying.

```bash
"$AH" update --dry-run
"$AH" update
```

The default and literal `latest` select the latest published stable GitHub release. The updater checks that the tag resolves to the commit recorded in the release. A bare version such as `2.2.0` pins the corresponding `v2.2.0` tag and bypasses the publication check, including for historical tags without a GitHub Release. Use `update 2.2.0 --dry-run` to preview a pin. Installation and updates, including previews and explicit pins, need access to GitHub. Preview uses temporary files and leaves the installed checkout and managed state intact.

An update to the installed commit is a no-op if managed state is intact. Updates preserve the skill links, regenerate the selected clients' profiles and leave project files alone. A dirty checkout, changed client files or incompatible hook templates can block an update. Resolve the cause before retrying.

Starting with 2.3.1, the updater accepts `.DS_Store`, `Thumbs.db` and `desktop.ini` anywhere in the worktree. Each must be an untracked regular file with a single filesystem link. Other untracked or ignored files, tracked changes and unexpected Git internals still block the update. A preview or no-op leaves the metadata in place. After a successful update, cleanup removes verified metadata with the retired checkout.

The updater restores the prior state if a transaction fails before the new installation is committed. If cleanup fails after commit, the new installation and journal remain in place. After an interruption or if directed to recover, use the saved, verified archive from its download directory. Recovery uses local transaction data. Keep that data until recovery completes. If the command reports a `stage` or `previous` directory without a journal, inspect it manually and move it aside before retrying. Keep it with your recovery data until you verify the installation.

```bash
python3 -I -B -X utf8 ./ah-bootstrap.pyz recover
```

The original `2.0.0` tag only provides a Bash launcher and cannot be installed by the native Windows updater. A pin to a release that predates the updater can remove the managed launcher's `update` command. Use the saved archive to preview and return to the latest tested release.

```bash
python3 -I -B -X utf8 ./ah-bootstrap.pyz update latest --dry-run
python3 -I -B -X utf8 ./ah-bootstrap.pyz update latest
```

In Git Bash use `python` in place of `python3`. In PowerShell use `python.exe -I -B -X utf8 ./ah-bootstrap.pyz` followed by the same arguments.

### Upgrading from 2.3.0

If Finder has added `.DS_Store` to the managed checkout, the 2.3.0 launcher can reject the update. Download `ah-bootstrap.pyz` from a published [release](https://github.com/MSergW/agent-harness/releases) at 2.3.1 or later. Verify its SHA-256 against that release. With clients closed, run these commands from the archive’s directory outside the managed checkout. Check the preview before applying.

```bash
python3 -I -B -X utf8 ./ah-bootstrap.pyz update latest --dry-run
python3 -I -B -X utf8 ./ah-bootstrap.pyz update latest
```

Use the platform-specific Python command above on Git Bash or PowerShell. Keep the verified archive for recovery.

## Migrate a versioned installation

The previous install instructions used shallow clones under `~/.local/share/agent-harness/<version>`. Treat that directory and the files pointing to it as a migration. Rehearse on a disposable account and project worktree before touching a live install. Run `make check` to exercise the [offline migration fixture](../tests/test_migration.py), which uses disposable homes and worktrees, start-only and guarded hooks, and an interruption followed by restoration and retry.

1. Stop all clients and scheduled writers. Inventory each legacy checkout, including local changes and untracked files. Find skill links or junctions, generated profiles, hook settings and other references in every known client home, custom config directory, project, script and worktree. Record the paths, targets, hashes, permissions, hook events, guard modes and timeouts. Confirm ownership. Resolve ambiguous or customized managed entries before proceeding.
2. Keep a private backup and a restoration script outside the installation and the project trees. Back up files byte for byte with their permissions and preserve links as links. Use a same-volume backup directory for each rename. Confirm the chosen release in a disposable install and test the restoration sequence there.
3. Recheck the recorded files and targets to detect drift. Move only the verified managed client links and profiles aside. Rename the entire legacy parent directory into the backup location, including shallow Git data and local work, leaving `~/.local/share/agent-harness` absent. From the download directory, run the bootstrap preview and install the chosen version with the same clients and client config directories. Restore if the preview shows conflicts or if the install fails.
4. For each recorded project or worktree that uses hooks, check its settings again and preview the hook command from that project. For a Codex start-only entry use `"$AH" hooks --clients codex --start-only --write . --dry-run`. For a guarded entry omit `--start-only`. Apply independently for each recorded client by dropping `--dry-run`. Compare the parsed JSON to the saved settings and verify the corresponding managed commands now reference the fixed root. Preserve every event, matcher, guard setting, timeout, unrelated key and custom command. If the merge would change any of those or replace more than the verified old groups, stop and restore.
5. In fresh sessions verify the skill, profiles and version for each installed client. Exercise the recorded hooks from their projects, including worktrees, and confirm the guard only where it was present before. Compare with the inventory, rescan for old paths and check the development checkout and project status. Repeat the update preview. Keep the backup until all checks pass and any obsolete files have been explicitly approved for removal.

If anything fails, stop clients and preserve unexpected changes separately. If the bootstrap left an interrupted transaction, run the standalone `recover` first. Quarantine the new checkout, its private state and its verified client entries outside the active paths. Return the legacy directory and original client links and profiles to their recorded paths. Restore the exact project settings and permissions. Verify the old version and its references before reopening clients.

## Language preferences

Run `"$AH" language` or `& $AH language` to print the configured fields as JSON. This works without project hooks. See [language preferences](language.md) for examples and precedence.

## Optional project hooks

```bash
"$AH" hooks --clients codex --start-only
"$AH" hooks --clients codex --start-only --write . --dry-run
```

The first command prints JSON. The second previews destination paths. Remove `--dry-run` to apply the merge after checking the project settings. Session start provides repository context, including recent commits and an excerpt of `PROGRESS.md` when available. Omit `--start-only` to add a shell guard that checks for common destructive commands. The guard uses heuristics and cannot enforce access control. Reapplying `--start-only` removes the managed guard.

### Automatic Claude project notices

On a Mac with a desktop session, Apple developer tools and a trusted, stable Harness checkout, run these commands from the project root. Preview the generated groups first. Check existing settings for other handlers and keep a backup.

```bash
"$AH" hooks --clients claude --notices
"$AH" hooks --clients claude --notices --write .
claude
```

The second command merges SessionStart, the shell guard and one PreToolUse group in `.claude/settings.local.json`. Future ordinary sessions use it automatically. No launcher, extra terminal, temporary session settings or worker marker is required. A plain hooks reinstall preserves the opt-in. To remove managed notices while keeping the guard, run `"$AH" hooks --clients claude --no-notices --write .` and restart Claude. Use `--start-only` to remove both managed checks. Inspect customized groups separately. Disable notices before moving to a headless client or downgrading.

**Covered calls wait for a visible window.** The handler builds a temporary AppKit panel and normally keeps it up for six seconds before returning. Project windows for one local user queue across sessions. A failed build, unavailable desktop, hidden panel or excessive queue delay returns a denial when the handler runs. The internal deadline is 28 seconds with a 35-second client timeout. Check tool history before deciding how to recover. Disabled hooks, client interruptions and broken installations can bypass this mechanism. Visibility means some window area was visible. It does not establish human receipt or grant permission.

- Each Agent attempt shows a count of one and recognized roles and requested model aliases. Custom or missing values appear as unknown. The hook never displays prompt text, descriptions or shell arguments. English and Russian follow the notes preference. Keep reporting the actual approved assignment, effort and review decisions before delegating. The window cannot infer them. For exact matching use [plan-bound windows](#plan-bound-project-windows) or the separate terminal receiver. Combining both modes may show two notices.
- Bash inputs beginning with literal `gh pr create`, `git push` or a path ending in `/bin/ah` with `pr open` trigger an attempt notice. A push may have no PR. Wrappers, aliases, compound prefixes, other clients, direct edits and hosted API calls are outside this detector. Still verify and report the full [publication declaration](#notices-before-pr-publication) before acting.

#### Automatic step preparation

For a **dedicated macOS project**, install the coordinator once from the same trusted checkout. This adds a SessionStart instruction to the normal notice and guard hooks. A batch restricts Agent calls for the entire project, including other sessions. Check the existing settings before applying.

```bash
"$AH" hooks --clients claude --coordinate --write .
claude
```

Ask Claude to execute an agreed step of your Markdown working plan. For example, a plan could contain `- [ ] 2g. [standard] [parallel] Have Explore and general-purpose independently read sample.txt and compare their first lines.` Give the actual approval and review decisions in the conversation. No selector file, JSON, extra terminal or special launch flags are required. The coordinator reads the plan and writes the briefs. Tell it which work is approved if the scope is ambiguous. A checklist entry alone grants no permission.

The coordinator runs `ah notice claude --plan FILE --prepare-step ID` with `--owner-approved`, `--outside`, `--plan-attack` and `--second-opinion` declarations. Each decision uses one of the [notice states](#per-session-claude-agent-notices). It supplies one UTF-8 line per worker through a quoted here-document, with role, public scope, public purpose and a single-line prompt separated by pipes. Only the prompt may contain further pipes. Keep secrets out of all fields. Command history and tool output can include the briefs. The usual 128-worker and 128 KiB limits apply to input and generated selectors.

The CLI checks both project hooks, validates the pending step and selects a model for each role, then reserves a batch and returns private Agent inputs. Claude must check them, use the exact calls and wait for every successful result before invoking `--finish-batch TOKEN --results-checked`. This releases only its own unexpired coordinator batch after every window reported visibility. The batch lifetime defaults to 300 seconds. Select `--timeout` up to 3600 seconds for longer tasks. Neither the declarations nor the display receipts independently prove permission or worker success. The coordinator interprets prose and checks results. It can miss instructions. Verify the notices and tool history.

If anything fails, stop and inspect history. After all windows close, the owner can [clear the batch](#plan-bound-project-windows) and recheck the plan before assigning unfinished work. Avoid retrying spent calls. Reinstalling normally preserves coordinator mode. After cleanup, `--notices` restores ordinary notices without the coordinator instruction. `--no-notices` removes both. Restart Claude after changing the hooks.

#### Plan-bound project windows

Use this mode in a dedicated project when the owner has approved the work and every due decision has been checked. **Arming restricts Agent calls for the whole project, including other Claude sessions, until cleared.** Bash notices stay unchanged. Start in the physical project root after installing `--notices` above. Use the [working plan and selectors](#assignments-from-a-working-plan) below. Keep selectors and generated calls private. Read the actual decisions from the approved work, including any unanswered offers. The plan supplies a unique pending step and its routing tier. The coordinator supplies each assignment's public text and decisions. No hook verifies consent.

```bash
"$AH" notice claude --plan work.md --arm-project --timeout 300 < selectors.json
claude
```

The first command checks the local hook registration and prints private Agent inputs including prompts. Review them. Give only the approved calls to the coordinator in the fresh ordinary session. Use each object exactly, including its generated `ah-work:` description, without extra fields or background requests. No other terminal or session flags are needed. Do not mix with the per-session receiver. The client can still schedule work in the background. Dispatch sequentially to avoid the window queue deadline.

- The first exact match binds the batch to one client session. The handler checks project root, role, requested model, ID and exact prompt digest. An unmatched, expired, repeated or stale call is denied. Each localized panel shows one assignment including step, scope, purpose, count, role, requested model, effort and the coordinator's declarations. The handler checks the plan again before display and after closing. A later change remains possible.
- A private per-user temporary file holds public fields, plan path and digest, batch ID, expiry and hashed identifiers. It contains no prompts. The lifetime is 1–3600 seconds, default 300. Expiry stops calls but does not erase the file. A missing file rejects marked calls and restores ordinary handling for unmarked calls. Disabled hooks, client overrides, same-user changes or removal of project state can bypass coverage. The marker grants no permissions.
- An ID is spent before display, even if the panel fails. On denial, interruption, a busy window or missing output, stop and inspect tool history. Once windows have closed, clear from the same directory. Check authorization and the current plan again before preparing only the remaining work with new IDs.

```bash
"$AH" notice claude --clear-project
```

Clear after completion and before removing hooks or moving the project. This leaves the ordinary project windows and guard installed.

### Per-session Claude Agent notices

`ah notice claude` is an experimental POSIX adapter for an explicitly planned foreground call. Use a separate terminal you can see. It does not install hooks, start Claude, edit client profiles, or check the truth of an approval. The coordinator must verify the plan, permission, scope and required decisions independently. The following example assumes those checks are complete and you have permission to read a disposable `sample.txt`.

In terminal A, start in the project root and leave the receiver running. The example digest covers exactly `Read sample.txt and report the first line.` encoded as UTF-8 without a trailing newline.

```bash
"$AH" notice claude --language en --timeout 300 <<'JSON'
[{
  "id": "read-one",
  "step": "2a",
  "scope": "sample.txt",
  "purpose": "Check the first line",
  "role": "ah-plan-reader",
  "model": "opus",
  "effort": null,
  "prompt_sha256": "484bc5068e2d8b254911c7536bbbb5b01e733ef4ab03172577dd95228abbed25",
  "approval": "owner-approved",
  "outside": "declined",
  "plan_attack": "completed",
  "second_opinion": "declined"
}]
JSON
```

The first stderr line gives a fresh `session_id` and a temporary `settings` path. In terminal B in the same project, substitute those values below. The example uses Claude Code and consumes client quota. Inspect existing client policies and hooks before combining them with these settings.

```bash
claude --session-id '<session_id>' --settings '<settings>' \
  --agents '{"ah-plan-reader":{"description":"Read the assigned sample","tools":["Read"],"model":"opus","prompt":"Read only the assigned sample."}}' \
  'Call Agent once with exactly {"subagent_type":"ah-plan-reader","description":"read-one","model":"opus","prompt":"Read sample.txt and report the first line."}. No other calls or retries.'
```

Use a new ID per assignment, even for the same role and prompt. The case-sensitive ID and the part after `ah-plan-` each start with a lowercase ASCII letter and use up to 32 lowercase letters, digits or hyphens. The built-in role `ah-plan-critic` is excluded and cannot be registered. For these reserved roles the description must equal the ID. Include the explicit requested model (`opus`, `sonnet` or `haiku`). Omit effort and other overrides from the call. Only `run_in_background: false` is also accepted. Compute a digest locally with `printf %s 'exact prompt' | shasum -a 256`.

Provide 1–128 assignments in one UTF-8 array up to 128 KiB. All fields are required. Use only public printable text without pipes or surrounding whitespace for step, scope and purpose (32, 120 and 100 characters respectively). The only supported approval declaration is `owner-approved`. Each offer has its own status, one of `completed`, `declined`, `unanswered` after plan confirmation, `inapplicable`, or `off`. Never classify silence as refusal. An unmet mandatory check still blocks the work. Use `--language ru` for Russian. The default uses the notes preference, falling back to the reply preference. Russian selects `ru`, other languages default to English.

The receiver checks the session, working directory, assignment and call ID. The hook sends a prompt digest over a private Unix socket. Public fields go to stdout. Success means one complete line was written before the hook returned control to Claude. It neither confirms visibility nor grants permission. The hook denies a reserved call when it cannot verify the assignment or receipt. Check the terminal and tool history on failure. Emission may be unknown after a partial write or lost reply. Never resubmit automatically. A consumed ID stays reserved even if writing fails.

#### Assignments from a working plan

For a plan containing `- [ ] 2b. [deep] Verify sample.`, prepare a private JSON file with one selector per worker. Supply the actual approval and offer decisions. Keep prompts and private files out of version control.

```json
[{
  "id": "read-one", "step": "2b", "role": "general-purpose",
  "scope": "sample.txt", "purpose": "Check the first line",
  "prompt": "Read sample.txt and report the first line.",
  "approval": "owner-approved", "outside": "declined",
  "plan_attack": "completed", "second_opinion": "declined"
}]
```

```bash
"$AH" notice claude --plan work.md --preview < selectors.json
"$AH" notice claude --plan work.md --panel < selectors.json
```

Preview prints **private tool inputs including prompts** to stdout and exits. Check them against the approved work. Start a fresh Claude session as above using the second command's settings and UUID. Request those exact foreground calls with roles available to that client. Neither command starts an agent. For ordinary workers the generator uses the step tier and the same overrides as `ah route claude`. The built-in `ah-reviewer` and `ah-security-reviewer` use the Claude models from their specialist profiles in this checkout, regardless of tier or worker overrides. The reserved `ah-plan-critic` remains excluded. The receiver checks the exact prompt digest and the entire plan digest before each emission. A detected change ends the session. Recheck approval before starting over. There is no file lock or proof of consent.

Use a regular unlinked UTF-8 plan up to 1 MiB, with no symlink components. Use a relative project path or the physical path on macOS. Match a unique top-level pending ID with digits and an optional lowercase suffix, followed by a period and one of `[light]`, `[standard]` or `[deep]`. Checked, duplicate and deferred selectors fail. Fence examples at the top level. For multiline HTML use separate lines and close every block. The reader skips HTML comments and `pre`, `code`, `script`, `style` and `textarea` blocks. Other HTML tags at the start of a line, including `<div hidden>`, can invalidate the plan. Put HTML examples inside fenced code. Fences beginning on a list marker and ambiguous inline block openers can cause rejection. A bare task under an example heading counts as work. This limited checklist reader never executes plan prose.

Ordinary roles use `description` equal to `ah-notice:<id>`. The generator adds this marker. For a hand-built manifest add `"binding":"marked"` to each ordinary assignment. Names begin with an ASCII letter and contain up to 64 ASCII letters, digits, underscores or hyphens. The reserved namespace keeps its earlier rules. **Unmarked ordinary calls bypass the adapter**, including calls where a model drops the marker. Check the actual tool history for omissions.

#### Display and lifecycle

With `--panel`, the terminal remains mandatory. On macOS the receiver builds a temporary AppKit helper using Apple command line tools. Its scrollable window shows the newest notice first and stays available for up to six seconds after the last visible notice at shutdown. Per-ID stderr status `panel=visible` means AppKit reported at least partial visibility after drawing. It proves neither full readability nor that an agent started. `panel=fallback reason=...` reports a terminal-only guarantee, including unsupported POSIX desktops, missing tools, hidden windows and timeouts. If diagnostics are blocked, panel state is unknown. A failed terminal write still denies the call. Windows lacks this session adapter.

The receiver stops after consuming all assignments, on Ctrl-C, expiry (1–3600 seconds) or detected plan drift. Nonzero status indicates an error, rejection, interruption or unused assignments at expiry. Temporary files are cleaned up on ordinary exit. An empty owner-only directory `/tmp/ah-notice-<uid>` stays in place to protect stale paths. Session settings pin the dispatcher independently of project hooks. Stop both processes before updating or rolling back, then regenerate settings. A missing or legacy dispatcher prevents setup. Stale settings cannot reach a stopped receiver. To remove the adapter, close the session and launch without the temporary options. No profile migration is needed.

A missing interpreter, disabled or skipped hook, another client or same-user tampering can bypass this channel. Keep the two [manual boundaries](#planning) separate. Before a direct edit the coordinator reports the approved step, scope, decisions, own model and reason for editing. Before opening or updating a PR it verifies the full range and reports the checked head, files, review, latest check and gaps at the applicable publication point. Neither action runs through this Agent hook. See the [integration plan and limits](plans/done/procedure-control-2.9.md).

### Notices before PR publication

To open a new PR use `ah pr open`. Run it on the task branch after review and the project check:

```bash
"$AH" pr open --plan docs/plans/export.md --title "feat: export orders" --body-file /tmp/body.md --reviewed BASE_SHA HEAD_SHA --check PASS_WITH_GAPS --gap "No live import"
```

The command compares the reviewed range with the local head and the target branch, pushes the commit, reads both remote branches back, prints the notice, opens the PR through `gh` and confirms its head. It stops before the push if the plan file is missing or the review covers a different range, and before creating a PR if the push fails or the commits differ. It then marks the [run report](#run-reports) as final. If no report existed, it creates one from the PR base and leaves it a draft for the coordinator to fill in and close with `ah report PLAN --final`. Use `--base` for a target other than `main` and `--panel` for the macOS window. It grants no permission to publish.

For an existing PR, or to show a notice separately, use `ah notice pr` in an operator-visible POSIX terminal after independent authorization, scope and readiness checks. For a new PR, first push the verified commit to its intended branch and read back both remote tips. For an existing PR, give the notice **before the push** that updates it. Recheck the local head, both remote tips and PR state immediately after emission and stop on drift. A failed or partial write must stop publication. Never retry automatically.

The command reads one UTF-8 JSON object on stdin (128 KiB maximum). This example only displays a synthetic notice.

```bash
"$AH" notice pr --language en --panel <<'JSON'
{
  "action": "open", "simulation": true, "pr": null,
  "base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "head": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "remote_base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "remote_head": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "files": ["tests/test_label.py"],
  "review": {
    "base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "head": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "result": "OK"
  },
  "checks": [{
    "base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "head": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "result": "PASS"
  }],
  "gaps": []
}
JSON
```

For `update`, supply a positive PR number and the previous remote head, distinct from the pending head. Use full lowercase Git IDs of one length. Set `simulation` to false only for actual work. List the complete public repository-relative paths and ordered attempts. Earlier results may include `FAIL`, `BLOCKED` and `INTERRUPTED`. Only the last check on the exact reviewed range qualifies. Supply a nonempty public `gaps` list for `PASS_WITH_GAPS` and an empty list for `PASS`. Each path or gap is limited to 512 printable characters without pipes or outer whitespace. Both localized lines must fit 8,192 UTF-8 bytes. A longer file list is shown as a count per top-level folder.

The command validates consistency and emits a coordinator report. It cannot verify the truth or completeness of the input, grant authority, run Git or intercept a separate publication command. A zero exit means the terminal write completed. Use the same [panel and fallback rules](#display-and-lifecycle) as for Agent calls. Keep the report outside captured tool output if the owner must see it before the action.

### Guided Claude trial

This opt-in experiment spends Claude quota. Use an already trusted **empty disposable project** owned by you (mode 0700, private parent directory) with ordinary CLI authentication only when authorized. From the harness checkout, run one action at a time. Each command requests a new interactive Claude Code session and one native foreground worker.

```bash
python3 -I -B tools/claude_trial.py --live --project "$EMPTY_PROJECT" --action open --panel --language ru
python3 -I -B tools/claude_trial.py --live --project "$EMPTY_PROJECT" --action update --panel --language ru
```

The runner uses a private pseudo-terminal and never answers login or trust prompts. It displays notices on the caller's terminal, drains the client interface privately and prints event times in monotonic nanoseconds on stderr. It attaches temporary settings and generates the exact Agent request from a pending step. The fixture assumes owner approval, completed plan critique and declined external checks. The worker reads a fresh sample and returns JSON for a trimming test. Only the matching Agent call, worker lifecycle, read and result can satisfy the transport. The fixed shell request starts the local simulation. The runner checks the actual committed case and range, sends the PR report outside Bash capture and verifies local Git and simulated PR state. Closing the trial removes its temporary project inputs if unchanged. Authentication and session history may persist in the client profile.

The trial uses a local bare remote, a deterministic fixture review and a local PR record. It does not publish to GitHub. Guided success cannot establish unprompted compliance, universal interception or delivery to a person. See [step 2d](plans/done/procedure-control-2.9.md#step-2d--guided-claude-trial-and-pr-notices).

## Planning

```bash
"$AH" route codex deep
```

Choose `light`, `standard` or `deep`. The output includes a worker recommendation, procedure fingerprint and project preferences. The command starts no models. Check availability in your client. To override a worker recommendation, put a mapping such as `{"claude":{"standard":"sonnet"}}` in `~/.config/agent-harness/models.json`. Specialist profiles have their own model settings.

The [entry skill](../entry/SKILL.md) reads project choices from `.harness/features.toml`. For example, this project requests automatic critique with other steps proposed first.

```toml
idea_attack = "auto"
plan_attack = "auto"
outside = "manual"
second_opinion = "manual"
acceptance = "manual"
docs_sync = "manual"
```

Use `auto` for applicable steps after announcing the model and count, `manual` to wait for approval and `off` to skip unless explicitly requested. A deep plan can use four critics and a judge. Sharing data and incurring charges require separate authorization.

Even a single concurrency test calls for an enabled `second_opinion` offer alongside plan confirmation, including when a small plan is exempt from `outside`. If the coordinator omitted a required offer, it must make it before starting. If the owner approves the plan and leaves an optional offer unanswered, record `not sent (unanswered)` once in Decisions and continue authorized local work. A mandatory check stays open.

Before delegating or editing a [planned step](../core/skills/plan/SKILL.md#execute-or-resume), the coordinator states the step, scope, approval basis and applicable external decisions. It gives the assignment, role, count, requested model and effort or explains the direct edit and names its own model.

Before each [planned push](../core/skills/git-commit/SKILL.md#1-check-authority), the coordinator compares every commit and file since the intended base with the approved scope and pushes only the checked commit ID. If the owner expands scope to include an unrelated commit, repeat review and the full check after approval.

A branch without a PR can receive checked intermediate pushes. Opening or updating a PR requires verification of the whole plan and a notice covering the head, files, review, latest check and gaps. For a new PR, read back the remote head and base after pushing, verify the full proposed diff, give the notice and open the PR. For an existing PR, verify locally and give the notice **before pushing**. Confirm the resulting head and base in both cases.

These are coordinator instructions. They do not intercept native tools or prove live display. Report missed or late notices even after recovery. See the [synthetic cases](plans/verification-examples.md#checking-a-planned-action).

### Run reports

The coordinator keeps one report per plan in `~/.agent-harness/run-reports/<project>-<id>--<plan>.md`. You do not need to ask for it. All worktrees of a project share the same ID.

```bash
"$AH" report docs/plans/export.md           # create or refresh
"$AH" report docs/plans/export.md --final   # mark as finished
```

Each call refreshes the plan, branch, version, commits and external attempts at the top. The coordinator writes the rest below the marker, and a refresh never changes it. If you create the report late, pass the commit the run started from, the plan's Base, as `--base`. A new report with a base lists the commits since that base and the external attempts made since that commit's time. After reading a report you can move it to a `done/` folder. A later run of the same plan starts a new file.

`ask`, `review` and `plan-review` add the provider, command, project, branch, start, duration, limit and outcome to `~/.agent-harness/external-attempts.jsonl`. Questions and answers are not copied there. Reports stay on your machine and outside Git. Delete them when you no longer need them.

The Codex sandbox does not allow writes to this folder by default. The coordinator requests approval for the command. If the report cannot be saved, it appears in the chat.

## Specialist memory

```bash
"$AH" cards reviewer "empty result" --compact --no-log
"$AH" memory search plan-critic "rollback"
"$AH" memory show reviewer full-replace-update-drops-fields
"$AH" audit
```

Use `reviewer`, `plan-critic`, `security-reviewer` or `ui-reviewer`. The first three have native profiles. The [browser verification procedure](../core/skills/verify/SKILL.md) uses the UI cards. Use `hit ROLE CARD_ID --note TEXT` when a card directly uncovered a finding. Usage logs and notes live under `~/.agent-harness` or `HARNESS_MEMORY_DIR`. Keep sensitive details out of notes.

## External requests

Obtain approval for the provider, material and potential charges before running any of these examples. Replace the sample paths and branch with your own.

```bash
"$AH" ask codex "Which boundary case is missing?" --transport api --files tests/example.py
"$AH" review claude --base main --task "Check rollback" --files src/storage.py
"$AH" plan-review agy docs/plan.md --lenses data,ops --transport api
```

The default transport uses an installed, authenticated CLI. For API access, set `OPENAI_API_KEY` for Codex, `ANTHROPIC_API_KEY` for Claude or `GEMINI_API_KEY` or `GOOGLE_API_KEY` for Antigravity (`agy`). Keep keys outside the project. Use `--model` to select an available model.

| Command | Material included |
|---|---|
| `ask` | Question or `--brief FILE` plus optional `--files` attachments. Use `--brief -` to read standard input. |
| `review` | Changes against `HEAD` or `--base`, including eligible untracked files. `--files` narrows the diff. |
| `plan-review` | Plan and optional `--files` attachments. The available lenses are `data,ops,users,security`. |

Both review commands include specialist instructions and active cards by default, support `--context` attachments and require a Git project. The owner task accompanies the review. Inspect the material before granting permission.

- **Default scope.** Both transports omit the checkout. Without `--files`, `review` includes all eligible changes, even concurrent edits. Paths are literal and a directory selects its descendants. Expect three lines of surrounding context, possible function headers and potentially entire new, rewritten or deleted files. Plan attachments and `--context` supply full text. Add specific callers with `--context` if a reviewer needs them.
- **CLI tools.** Inline reviews do not need project browsing. A large diff or context may require the provider to read a temporary `change.diff`. For this file, Codex needs a shell, Claude needs Read and agy needs read_file. Confirm tool access before approving that request. The API only accepts assembled text and rejects oversized input. Narrow the request if necessary.
- **Opt-in checkout.** Earlier CLI reviews supplied a filtered project copy automatically. To restore that visibility obtain separate approval for `--full-project`. It adds eligible tracked and untracked files from the current working tree, even with a limited diff or a different base. This includes other workers’ unfinished edits. The API rejects the flag. The pre-launch summary is informational. Zero additional checkout files still allows diff or plan text and attachments. These limits describe what the harness supplies. They do not isolate an installed provider from the operating system.

For a single `plan-review`, use an explicit `--model` from the approved deep route with any of the following options. Check the route and provider separately. A model name alone cannot establish the reasoning tier.

- `--goal FILE` supplies the approved original request separately from the plan. Keep `--task` short and non-sensitive because command arguments can be visible to other processes. Compare the `manifest=` digests on stderr to detect different evidence or attachment delivery across runs. Check model, effort and prompt choice separately. A mismatch can surface after both calls have consumed quota.
- `--brief -` reads a replacement assignment from standard input. Inspect the exact text before approving it. This replaces the lens assignment and premise question. Use either a brief or `--lenses`. Add `--no-cards` to omit the memory bundle, card citations and load record. The specialist role and access limits still apply. Use stdin or private scratch for comparisons. An eligible brief inside the repository also travels with a full checkout, even in the standard arm.
- `--goal FILE` and `--brief FILE` accept nonempty UTF-8 project files subject to exclusions, or private files directly inside `~/.agent-harness/scratch`. Approve the specific files before use. Keep the scratch directory and files accessible only to your account. Avoid links and aliases.
- `--effort LEVEL` passes the level to the CLI. Omit it for API requests or when the approved route leaves effort to the client. Check the requested and reported model on stderr. A missing CLI identifier appears as `unverified`. Conflicting model evidence stops the review. Only `opus` and `sonnet` expand as Claude aliases. Use canonical IDs for other models. A different Claude minor release or a `[1m]` context variant needs separate verification.

With these options, CLI reviews report read coverage on stderr. Codex and Claude receive the plan through stdin. The agy CLI uses `read_file` on `question.txt`. From 46,080 UTF-8 bytes it receives numbered `question-1.txt`, `question-2.txt` and subsequent parts, each below that size. The same rule applies to large temporary context (`change-1.diff`, `change-2.diff`, …). Approve all required parts. Narrow the request if it needs more than 64 question and context parts combined or exceeds the command-line limit. A synthetic 64,851-byte question triggered a second read at offset 46,080 in agy 1.6.7. Other versions may differ.

| Report | Interpretation |
|---|---|
| `read_telemetry=verified_eof` | Completed read ranges cover each required temporary file through its end. This measures delivery only. |
| `read_telemetry=incomplete` | Evidence of a missing part, failed read or range gap invalidates the response even after a successful process exit. |
| `read_telemetry=unobserved` | The CLI supplies insufficient read evidence. Report that limitation. Requested offsets alone cannot establish completed ranges. |

`neighbor_reads` records observed checkout paths when available. Distinguish files present in the checkout from files actually inspected. A clean process exit cannot establish that the reader checked every relevant file.

Give each trial a private `AH_ASK_DIR` **outside the project** before its first call. The filter recognizes the current directory setting. If a previous run saved a conversation elsewhere inside the repository, exclude that entire location before using `--full-project`. A digest mismatch after dispatch cannot undo a transfer.

For additional path exclusions, merge the relevant fields into the project's `.harness/settings.json`.

```json
{
  "secret_paths": ["billing.txt", "*.private"],
  "review_exclude": ["internal"]
}
```

These patterns filter paths. They cannot detect secrets embedded in other files or pasted into a question. Use regular UTF-8 project files for attachments and avoid symlinks and `..` path components.

Protect conversations stored in `~/.agent-harness/ask` or `AH_ASK_DIR`. The directory must be private to your account. `ask --resume ID --brief -` resends saved messages, including inline attachments, using the same provider, transport and model. A temporary diff and checkout are unavailable on resume, but replies may quote them. Require approval for all saved messages, even from earlier versions. Start a new conversation if the scope narrows. CLI reviews and all CLI resumes pass an allowlist of environment variables. Older sessions do not identify their origin, so this also affects ordinary resumed `ask` conversations. Custom variables available to a first `ask` call may be absent on resume.

### Five ways to ask for a second opinion

Choose one example and substitute your preferred provider. Each command starts a separate conversation. The labels in the comments describe the goal of the question.

```bash
# unblock
"$AH" ask claude "Raising the timeout from 5 to 10 and then 20 seconds did not stop duplicates. Which assumption should we test first, and how?"

# tie-break
"$AH" ask codex "A worker can crash after sending an email but before saving the result. Compare resending with checking the provider by message ID. What test would distinguish the risks?"

# diagnose
"$AH" ask agy "Two concurrent saves both return HTTP 200, but the page shows stale data with caching disabled. Give two hypotheses and one experiment to tell them apart."

# claim-check
"$AH" ask codex "We assume a unique job ID protects against a late reply from an earlier attempt. Find a counterexample."

# prototype
"$AH" ask claude "Sketch an import dialog that previews row errors and lets users retry only failed rows."
```

## Testing the checkout

Windows tests use Node.js for offline provider stand-ins. Run `python -X utf8 -B -m unittest discover -s tests` on Windows. At the Agent Harness root, `make check` runs `python3 -B -m unittest discover -s tests` with Python's standard library. Check actual client integration separately in a [fresh session](../README.md#check-the-installation).

### Continuous integration

Run **Actions → Test → Run workflow** on the PR branch before merging. Ordinary branch pushes and pull requests do not start this workflow. After a merge, run Test on `main` to verify the candidate for publication. Manual runs never publish.

```bash
gh workflow run test.yml --ref main
```

On the first manual run for a commit on `main`, the workflow checks whether a two-parent merge has the same Git tree as its second parent (the PR head). The tree covers the entire checkout, including the workflow and tests. The check uses commit IDs, so it still works after deleting the PR branch. A match can save all four matrix jobs. The run summary links to the original attempt. The `main` badge reports workflow success even when the matrix was reused.

Tree reuse requires a completed manual Test run from a branch in the same repository and workflow. All four expected jobs and their required steps must have passed together in the source attempt. A newer failure, an interrupted retry, incomplete evidence or an unavailable API triggers a full run. Changed trees, squash and rebase commits without a second parent also run the full matrix.

To retest after a runner image or environment change, select `force_full` in the workflow form or run

```bash
gh workflow run test.yml --ref main -f force_full=true
```

A second dispatch on the same `main` commit also requests a fresh matrix. Use **Re-run all jobs** to retest the entire workflow. Other branches and manual runs on tags always run the matrix.

Pushing a new stable version tag such as `v2.10.3` triggers verification and can publish a release. The tag checks the latest manual Test run at the exact tagged commit. If that run reused the PR result, the tag independently checks the matching trees and the original full attempt again. Without verified evidence the tag runs all four jobs before publication. Creating a release for an existing tag does not trigger verification. See the [workflow history](https://github.com/MSergW/agent-harness/actions/workflows/test.yml) for individual runs.

Windows runs the full offline suite with two worker processes. Each test module runs in one process. Linux and macOS use sequential unittest discovery. The Windows step summary lists the ten slowest tests and per-module totals. Timings include per-test setup and cleanup. Module totals can overlap in wall time.

The Windows timer starts in the first workflow step before checkout and ends when the offline suite returns. It includes setup and launcher checks and excludes queue time and post-job cleanup. Above 180 seconds the workflow warns about slow execution. Above 300 seconds it requests investigation. These notices do not change the test result. The job timeout remains 12 minutes and the parallel suite has a 600-second deadline.

To reproduce the Windows suite from the checkout root, run `python -IB tools/ci_tests.py --jobs 2`. For serial diagnostics use `python -IB tools/ci_tests.py --jobs 1`. To restore the original CI control, use `python -B -m unittest discover -s tests -v` in the same Offline suite step and rerun the full matrix on the changed commit.

If GitHub explicitly reports that a hosted runner could not acquire a job, the separate retry workflow checks the full ref against the tested commit and requests one retry. It reads GitHub metadata without checking out the triggering code. Test failures, manual cancellations and retries are left for inspection. After a code fix, check the new commit manually or push a new version tag. Rerunning the old job tests the old commit.

### Publishing a release

Pushing a new stable version tag is the publication trigger. Manual runs, including those targeting a tag, only run checks. Review the intended commit before tagging.

1. Update `VERSION` to the new number without the leading `v`.
2. In [CHANGELOG.md](../CHANGELOG.md), move the release notes from Unreleased into one section for that version. Update the Unreleased comparison link. Use a heading like the example below, or the short form `## 2.3.0`.
3. Preview the notes from the checkout root with `python3 -I -B tools/release_notes.py v2.3.0` (Windows `python -I -B -X utf8 tools/release_notes.py v2.3.0`). Substitute the intended tag. This command works offline before the tag exists. Verify relative file links and run the [manual workflow](#continuous-integration) on the candidate commit.
4. After approval, create and push the new tag on the reviewed commit. The repository protects `v*` tags against changes and deletion. Check the [workflow history](https://github.com/MSergW/agent-harness/actions/workflows/test.yml) and [releases](https://github.com/MSergW/agent-harness/releases).

```markdown
## [2.3.0](https://github.com/MSergW/agent-harness/releases/tag/v2.3.0) — 2027-01-15

- Describe the user-visible change and any upgrade steps here.
```

The release job requires either a successful full matrix in the tag run or verified manual evidence and an intentionally skipped matrix. It reads the tagged revision, requires an exact version match and a single nonempty section, and checks the remote tag against the tested commit. It attaches `ah-bootstrap.pyz` to the release and records its SHA-256 and the tested commit in the release notes. The repository token has write access to contents only in that job.

The section body becomes the release description. Standard inline file links are pinned to the tag. Use simple Markdown links like `[guide](docs/reference.md#installation)` and avoid complex nested destinations. The preview shows the actual text.

For a transient publication error, rerun the failed job in the original tag push. On a retry, an existing published release must match the tested commit, uploaded archive and its checksum. Resolve any discrepancy manually. A conflicting draft or prerelease requires manual review. If the tested revision needs a fix, publish a corrected version under a new tag.

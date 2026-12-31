# Agent Harness command reference

[English](../README.md) · [Українська](../README.uk.md)

Run project commands from the root of the project you want to inspect. Set `AH` to the launcher in your checkout. The installer leaves your shell's `PATH` unchanged.

```bash
AH="$HOME/.local/share/agent-harness/2.2.0/bin/ah"
"$AH" --version
"$AH" --help
```

## Windows

Use a local NTFS checkout with Git for Windows and CPython 3.13+ on PATH. Open a fresh terminal after installation. Git Bash uses the Bash examples. In PowerShell replace `"$AH"` with `& $AH` after setting the launcher path.

```powershell
$AH = Join-Path $HOME ".local/share/agent-harness/2.2.0/bin/ah.ps1"
& $AH route codex deep
& $AH cards reviewer "empty result" --compact --no-log
& $AH install --clients codex --target-home (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
```

If execution policy blocks scripts, keep it in place. Run `python.exe -I -B -X utf8 "$AH_ROOT/bin/ah.py" --version` with the checkout path from the README and substitute any command for `--version`.

- Without symlink privilege, the installer creates a directory junction. No elevation or Developer Mode is needed. Avoid dollar signs, backticks, percent signs and exclamation marks in the checkout and Python paths because shells expand them differently.
- Reinstall project hooks after moving Python or the checkout. Windows hooks pin the interpreter used for installation. The optional guard recognizes common PowerShell commands and paths. It is a heuristic and cannot cover arbitrary scripts or clients that omit tool events.
- Use native provider executables or standard npm shims with Node.js on PATH. Custom batch wrappers are unsupported. For text input with complex quoting use a UTF-8 file and `--brief FILE`.
- History and temporary review material require local storage with Windows access control. Use a fresh private directory owned by your account. Access grants may include your account, SYSTEM and Administrators. Avoid junctions in private paths.

## Installation

Preview the actual destinations, then try writing to an empty temporary home.

```bash
"$AH" install --clients codex,claude --dry-run
trial="$(mktemp -d)"
"$AH" install --clients codex,claude --target-home "$trial"
```

To install for your account, run `"$AH" install --clients codex,claude` after inspecting the preview and backing up existing files. Specify the clients you use. Omitting `--clients` selects all three.

| Client | Skill link | Profile directory | Optional project hooks |
|---|---|---|---|
| `codex` | `~/.agents/skills/agent-harness` | `~/.codex/agents` | `.codex/hooks.json` |
| `claude` | `~/.claude/skills/agent-harness` | `~/.claude/agents` | `.claude/settings.local.json` |
| `antigravity` | `~/.gemini/config/skills/agent-harness` | `~/.gemini/config/agents` | `.agents/hooks.json` |

`CODEX_HOME` changes the Codex profile directory. `CLAUDE_CONFIG_DIR` changes both Claude directories. An explicit `--target-home` uses the paths in the table under the supplied directory.

- **LINKED** or **OK** means the skill points to the checkout's `entry/` directory. Look for three generated `ah-*` profiles under the selected client.
- **SKIP** on the skill link means the name is taken. The installer also skips that client's profiles. **skipped unmanaged** lists individual profiles left in place. Other writes can still succeed.
- Inspect conflicts before replacing anything. `--force` can replace a skill link and overwrite profiles, including custom ones. It refuses to delete a real skill directory. A failed install may leave earlier writes in place.

After launch, open a fresh session and ask the client to resolve the skill link. The real [SKILL.md](../entry/SKILL.md) lives under `entry/`. Go up one directory from `entry/` to find the checkout root and [shared rules](../core/AGENTS.md). If you move the checkout, check links, generated profiles and hook commands for absolute paths.

### Upgrading from 2.0.0

Keep the previous checkout until you verify the new one. With a separate 2.2.0 checkout, first check that the existing link and profiles belong to Agent Harness. Preview `install --clients codex --force --dry-run` and inspect the destinations. Back up any customizations before repeating without `--dry-run`. Regenerate optional hooks only in projects that use them. Repeat with the old launcher to roll back.

### Upgrading from 2.1.0

Follow the same preview and relink procedure above. Keep your existing language file. The installer leaves it alone.

## Language preferences

Run `"$AH" language` or `& $AH language` to print the configured fields as JSON. This works without project hooks. See [language preferences](language.md) for examples and precedence.

## Optional project hooks

```bash
"$AH" hooks --clients codex --start-only
"$AH" hooks --clients codex --start-only --write . --dry-run
```

The first command prints JSON. The second previews destination paths. Remove `--dry-run` to apply the merge after checking the project settings. Session start provides repository context, including recent commits and an excerpt of `PROGRESS.md` when available. Omit `--start-only` to add a shell guard that checks for common destructive commands. The guard uses heuristics and cannot enforce access control. Reapplying `--start-only` removes the managed guard.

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

Both review commands include specialist instructions and active cards, support `--context` attachments and require a Git project. **CLI reviews can inspect a filtered project copy beyond the paths in `--files`**, including untracked files. Use `--transport api` to send only the assembled text. Inspect prompts, diffs and file contents before authorizing a request.

For additional path exclusions, merge the relevant fields into the project's `.harness/settings.json`.

```json
{
  "secret_paths": ["billing.txt", "*.private"],
  "review_exclude": ["internal"]
}
```

These patterns filter paths. They cannot detect secrets embedded in other files or pasted into a question. Use regular UTF-8 project files for attachments and avoid symlinks and `..` path components.

Protect conversations stored in `~/.agent-harness/ask` or `AH_ASK_DIR`. The directory must be private to your account. `ask --resume ID --brief -` resends saved messages, including inline attachments, using the same provider, transport and model. Large diffs supplied via a temporary file are unavailable on resume.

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

The matrix runs automatically when you push a version tag matching `v[0-9]+.[0-9]+.[0-9]+`, for example `v2.10.3`. Ordinary branch pushes and pull requests skip the matrix, including changes to code and documentation. Creating a release for an existing tag does not trigger a second run.

To check a branch before tagging, choose **Actions → Test → Run workflow** and select the branch, or run `gh workflow run test.yml --ref main`. You can also select a tag. The README badge shows the last run on main. Check the [workflow history](https://github.com/MSergW/agent-harness/actions/workflows/test.yml) for a specific tag. A badge can predate the latest commit.

If GitHub explicitly reports that a hosted runner could not acquire a job, the separate retry workflow checks the full ref against the tested commit and requests one retry. It reads GitHub metadata without checking out the triggering code. Test failures, manual cancellations and retries are left for inspection. After a code fix, check the new commit manually or push a new version tag. Rerunning the old job tests the old commit.

### Publishing a release

Pushing a new stable version tag is the publication trigger. Manual runs, including those targeting a tag, only run checks. Review the intended commit before tagging.

1. Update `VERSION` to the new number without the leading `v`. Update versioned installation examples and links in both READMEs and this reference.
2. In [CHANGELOG.md](../CHANGELOG.md), move the release notes from Unreleased into one section for that version. Update the Unreleased comparison link. Use a heading like the example below, or the short form `## 2.3.0`.
3. Preview the notes from the checkout root with `python3 -I -B tools/release_notes.py v2.3.0` (Windows `python -I -B -X utf8 tools/release_notes.py v2.3.0`). Substitute the intended tag. This command works offline before the tag exists. Verify relative file links and run the [manual workflow](#continuous-integration) on the candidate commit.
4. After approval, create and push the new tag on the reviewed commit. The repository protects `v*` tags against changes and deletion. Check the [workflow history](https://github.com/MSergW/agent-harness/actions/workflows/test.yml) and [releases](https://github.com/MSergW/agent-harness/releases).

```markdown
## [2.3.0](https://github.com/MSergW/agent-harness/releases/tag/v2.3.0) — 2027-01-15

- Describe the user-visible change and any upgrade steps here.
```

The release job runs after every matrix job succeeds. It reads the tagged revision, requires an exact version match and a single nonempty section, and checks the remote tag against the tested commit. It uses the repository token with write access to contents only in that job. No personal token is required.

The section body becomes the release description. Standard inline file links are pinned to the tag. Use simple Markdown links like `[guide](docs/reference.md#installation)` and avoid complex nested destinations. The preview shows the actual text.

For a transient publication error, rerun the failed job in the original tag push. An existing published release is preserved. A conflicting draft or prerelease requires manual review. If the tested revision needs a fix, publish a corrected version under a new tag.

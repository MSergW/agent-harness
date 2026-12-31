# Agent Harness command reference

[English](../README.md) · [Українська](../README.uk.md)

Run project commands from the root of the project you want to inspect. Set `AH` to the launcher in your checkout. The installer leaves your shell's `PATH` unchanged.

```bash
AH="$HOME/.local/share/agent-harness/2.0.0/bin/ah"
"$AH" --version
"$AH" --help
```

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
- Inspect conflicts before replacing anything. `--force` can replace a skill symlink and overwrite profiles, including custom ones. It refuses to delete a real skill directory. A failed install may leave earlier writes in place.

After launch, open a fresh session and ask the client to resolve the skill symlink. The real [SKILL.md](../entry/SKILL.md) lives under `entry/`. Go up one directory from `entry/` to find the checkout root and [shared rules](../core/AGENTS.md). If you move the checkout, check links, generated profiles and hook commands for absolute paths.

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

## Testing the checkout

At the Agent Harness root, `make check` runs `python3 -B -m unittest discover -s tests` with Python's standard library. Check actual client integration separately in a [fresh session](../README.md#check-the-installation).

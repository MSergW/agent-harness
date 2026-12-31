# Language preferences

Choose how Agent Harness communicates with you and with delegated agents. The settings apply across projects for your user account. They work with or without project hooks.

## Set your preferences

Create or edit `~/.config/agent-harness/language` in your home directory. On Windows the path is `$HOME\.config\agent-harness\language` in PowerShell. Use a UTF-8 text file named `language`, with no extension. The installer leaves this file alone.

```ini
reply=Ukrainian
notes=English
steps=de
```

| Field | Where it applies | If omitted |
| --- | --- | --- |
| `reply` | Direct answers, questions and final summaries | Conversation language |
| `notes` | Short progress updates while work is underway | Effective reply language |
| `steps` | Task briefs sent to delegated agents | Effective reply language |

With this example, a progress update is in English, a delegated review brief is in German and the final answer is in Ukrainian. Set just `steps=en` to keep the conversation and progress updates in your own language while writing delegated tasks in English. You can override any channel in a request without editing the file.

These are instructions for agents that load the skill. Your client controls whether it displays progress or supports delegation. UI text, code, documentation, plan files and commit messages follow the project’s conventions. The settings do not translate tool output or change the language requested from an external provider by `ah ask`.

## Check what the agent receives

From the checkout run `./bin/ah language` in Bash or `& ./bin/ah.ps1 language` in PowerShell. For the example above the output is equivalent to

```json
{"reply": "Ukrainian", "notes": "English", "steps": "de"}
```

The command only prints configured fields. An empty object `{}` means no usable preferences were found. The agent applies the defaults in the table when it knows the conversation language.

The optional [SessionStart hook](reference.md#optional-project-hooks) includes the same fields when it finds a Git repository. Without a summary, the [entry skill](../entry/SKILL.md) asks the agent to read them using the CLI. After editing the file, start a new session or ask the agent to refresh its preferences. Try this read-only request.

> Use Agent Harness. Give one short progress update while you find the project’s test command. In your final answer, name the file that defines it. Leave files unchanged.

## Override the file

Set `AGENT_LANGUAGE_FILE` in the environment of the client that starts the session. Use an absolute path so the choice stays the same across project directories. Test a separate file before launching the client.

```bash
AGENT_LANGUAGE_FILE="$HOME/alternate-language" ./bin/ah language
```

```powershell
$env:AGENT_LANGUAGE_FILE = Join-Path $HOME 'alternate-language'
& ./bin/ah.ps1 language
```

A nonempty override selects one file. If it is missing, empty or unreadable, the result is `{}`. Unset the variable to use the default file again.

## File format

- Write one lowercase key and value per line. A `#` starts a comment. Unknown keys and invalid values are ignored. The last valid value for a key wins.
- Use language names such as `English`, `Українська` or `Brazilian Portuguese`, or codes such as `en`, `pt-BR` and `zh_Hant_TW`. Leave out quotes. The reader checks the format only.
- Each value may contain up to 64 characters. Files over 16 KiB are ignored. UTF-8 with a byte order mark and Windows line endings are supported.

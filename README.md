# Agent Harness

[![CI](https://github.com/MSergW/agent-harness/actions/workflows/test.yml/badge.svg?branch=main&event=push)](https://github.com/MSergW/agent-harness/actions/workflows/test.yml?query=branch%3Amain)

**English** · [Українська](README.uk.md) · [CLI reference](docs/reference.md) · [MIT license](LICENSE)

Agent Harness gives Codex, Claude Code and Antigravity a shared way to plan changes, reproduce bugs and review code. Install the skill once per user. Each project keeps its own instructions, test commands and approval rules.

## Install 2.1.0

Use Git and Python 3.9+ with SQLite FTS5. On Windows 10/11 install Git for Windows and CPython 3.13+ with `python.exe` on PATH. No WSL required. Keep the checkout in a permanent location because the installed skill links to it.

### macOS, Linux, Git Bash

```bash
AH_ROOT="$HOME/.local/share/agent-harness/2.1.0"
git clone --branch v2.1.0 --depth 1 https://github.com/MSergW/agent-harness.git "$AH_ROOT"
cd "$AH_ROOT"
./bin/ah --version
./bin/ah install --clients codex --dry-run
```

Replace `codex` in both install commands with `claude`, `antigravity` or a comma-separated list as needed. Check the preview and back up any existing files at the listed paths. A **SKIP** on the skill link leaves that client's profiles unchanged. An individual profile conflict can leave only some profiles installed. Resolve conflicts and preview again before proceeding.

```bash
./bin/ah install --clients codex
```

### Windows PowerShell 5.1 / PowerShell 7

```powershell
$AH_ROOT = Join-Path $HOME ".local/share/agent-harness/2.1.0"
git clone --branch v2.1.0 --depth 1 https://github.com/MSergW/agent-harness.git $AH_ROOT
$AH = Join-Path $AH_ROOT "bin/ah.ps1"
& $AH --version
& $AH install --clients codex --dry-run
```

Review the paths, then run `& $AH install --clients codex`. If script execution is restricted, use the [direct Python command](docs/reference.md#windows).

Check the output for the skill link and three profiles. Project hooks are optional. See the [installation reference](docs/reference.md#installation) for an isolated trial and custom client directories.

## Check the installation

Open a **new client session** in a project you know. Try this read-only request.

> Use the agent-harness skill. Resolve the real path of its SKILL.md and show the shared rules file you opened. Find this project's verification command and cite the file that defines it. Leave files unchanged and skip external requests.

The skill should resolve to `$AH_ROOT/entry/SKILL.md` and the shared rules to `$AH_ROOT/core/AGENTS.md`. Compare the answer with the project's instructions. To use the skill regularly, add a line like this to the project's `AGENTS.md`.

> Use agent-harness for planning and verification. Follow this project's checks and approval rules. Ask before sharing any content externally.

## Choose a task

| Goal | Procedure |
|---|---|
| Decide whether a change is needed | [Depth](core/skills/depth/SKILL.md) checks current behavior and asks `ah-plan-critic` for a counterexample when appropriate. |
| Plan a multi-step change | [Plan](core/skills/plan/SKILL.md) separates critique of the idea from review of the proposed steps. |
| Diagnose a bug | [Diagnose](core/skills/diagnose/SKILL.md) starts with a reproducible failure and a regression test. |
| Verify the result | [Verify](core/skills/verify/SKILL.md) combines project checks with independent review by `ah-reviewer`. Use `ah-security-reviewer` for sensitive boundaries. |
| Finish a task | [Git commit](core/skills/git-commit/SKILL.md) keeps changes focused. [Handoff](core/skills/handoff/SKILL.md) records decisions and outstanding work. |

External `ask`, `review` and `plan-review` requests can share code and incur charges. CLI reviews can read a filtered copy of the project even with `--files`. Check [what gets sent](docs/reference.md#external-requests) before authorizing a request.

## Developing Agent Harness

On Windows run `python -X utf8 -B -m unittest discover -s tests` with Node.js available for offline CLI fixtures. On macOS and Linux run `make check` at the checkout root. See [current status](PROGRESS.md), [design decisions](docs/decisions.md) and [ideas](docs/plans/ideas.md).

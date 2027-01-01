# Agent Harness

[![Last main check](https://github.com/MSergW/agent-harness/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/MSergW/agent-harness/actions/workflows/test.yml?query=branch%3Amain)

**English** · [Українська](README.uk.md) · [CLI reference](docs/reference.md) · [MIT license](LICENSE) · [Install](#install) · [Changelog](CHANGELOG.md) · [Credits](CREDITS.md)

**Agent Harness gives your coding agent a repeatable way to investigate a bug, plan a change and show that the fix works.** Install it once for Codex, Claude Code or Antigravity. Each repository keeps its own rules, test commands and approval decisions.

## What changes in a session?

Imagine a search page that always says “No results”. A test for a missing item passes even if the page never reaches the server. Try giving your agent this task after installation.

> Use Agent Harness to investigate empty search results. Reproduce the bug with a record that should appear. Before changing code, show which step loses it. After the fix, check a matching query, a genuine miss and a failed request.

The [diagnosis procedure](core/skills/diagnose/SKILL.md) asks for a repeatable failure before editing. A [review card](specialists/reviewer/memory/bitter_lessons/empty-result-hides-broken-pipeline.md) asks the reviewer to check a known record. Together they give you a concrete way to tell whether search works and whether a server error still looks like an empty result.

## Why share one installation?

The [original template](https://github.com/MSergW/agent-harness-template) copied the workflow into every project. Each improvement meant updating copies and reconciling shared guidance with local edits. In 2.x the shared procedures live in one checkout. Your project's `AGENTS.md` still decides how to build, test and work safely.

- **Before coding**, a plan critic can challenge an assumption while changing the plan is still cheap.
- **Before merging**, a fresh reviewer can check the diff against the intended behavior. Agent Harness includes three specialist profiles and 140 searchable cards across four areas — code review, planning, security and UI checks.
- **Between sessions**, the handoff procedure records decisions and unfinished checks in project files so the next session can pick up the work.

Start with the skill alone. Project hooks and external reviews are optional. See [how we tested reviewer behavior](docs/plans/done/research-k20.md) for a small experiment with 24 reviews.

## Guides

- [Specialists](specialists/README.md) and [specialist memory](docs/specialist-memory.md) cover when to request a review, how to find a card and how to contribute a lesson.
- [Six procedures](core/skills/README.md) pair sample requests with the evidence to expect.
- [Language preferences](docs/language.md) let you choose separate languages for answers (`reply`), progress updates (`notes`) and delegated tasks (`steps`). After installation, check them with `"$AH_ROOT/bin/ah" language` or `& $AH language` in PowerShell.

## Install

Use Git and Python 3.9+ with SQLite FTS5. On Windows 10/11 install Git for Windows and CPython 3.13+ with `python.exe` on PATH. The bootstrap creates one shared checkout at `~/.local/share/agent-harness`. If you already have a versioned checkout there, follow the [migration runbook](docs/reference.md#migrate-a-versioned-installation).

Download [ah-bootstrap.pyz](https://github.com/MSergW/agent-harness/releases/latest/download/ah-bootstrap.pyz) and open a terminal in its download directory. Keep the archive for recovery. The [release notes](https://github.com/MSergW/agent-harness/releases/latest) list its SHA-256 digest. If the release has no archive, wait for a tested release that includes one.

Replace `codex` in both install commands with `claude`, `antigravity` or a comma-separated list. Run the preview first. Apply only if the paths and selected clients are correct. To choose a version, replace `latest` with its bare version number, for example `2.2.0`.

On macOS, close Antigravity first. Selecting `antigravity` or `all` also grants the client [read access to the launcher, rules and language preferences](docs/reference.md#antigravity-on-macos). Review the proposed rules in the preview.

### macOS, Linux

Use the checksum command for your platform.

```bash
shasum -a 256 ./ah-bootstrap.pyz
# Linux: sha256sum ./ah-bootstrap.pyz
```

Continue once the SHA-256 matches the release notes.

```bash
python3 -I -B -X utf8 ./ah-bootstrap.pyz install latest --clients codex --dry-run
```

Run the install after checking the preview.

```bash
python3 -I -B -X utf8 ./ah-bootstrap.pyz install latest --clients codex
AH_ROOT="$HOME/.local/share/agent-harness"
"$AH_ROOT/bin/ah" --version
```

### Git Bash

```bash
sha256sum ./ah-bootstrap.pyz
```

Continue once the SHA-256 matches the release notes.

```bash
python -I -B -X utf8 ./ah-bootstrap.pyz install latest --clients codex --dry-run
```

Run the install after checking the preview.

```bash
python -I -B -X utf8 ./ah-bootstrap.pyz install latest --clients codex
AH_ROOT="$HOME/.local/share/agent-harness"
"$AH_ROOT/bin/ah" --version
```

### Windows PowerShell 5.1 / PowerShell 7

```powershell
Get-FileHash -Algorithm SHA256 ./ah-bootstrap.pyz
```

Continue once the SHA-256 matches the release notes.

```powershell
python.exe -I -B -X utf8 ./ah-bootstrap.pyz install latest --clients codex --dry-run
```

Run the install after checking the preview.

```powershell
python.exe -I -B -X utf8 ./ah-bootstrap.pyz install latest --clients codex
$AH_ROOT = Join-Path $HOME ".local/share/agent-harness"
$AH = Join-Path $AH_ROOT "bin/ah.ps1"
& $AH --version
```

If script execution is restricted, use the [direct Python command](docs/reference.md#windows). Project hooks are optional. See the [installation reference](docs/reference.md#installation) for client paths and [update and recovery](docs/reference.md#update-and-recovery) for later releases.

## Update

If Finder’s `.DS_Store` blocks an update from 2.3.0, use the [standalone bootstrap from 2.3.1 or later](docs/reference.md#upgrading-from-230).

Close active clients. Run from outside the installation and check the preview before applying.

```bash
"$AH_ROOT/bin/ah" update --dry-run
```

```bash
"$AH_ROOT/bin/ah" update
```

In PowerShell use `& $AH update --dry-run` and `& $AH update`. For recovery and updates from older pinned releases, see the [update reference](docs/reference.md#update-and-recovery).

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

External `ask`, `review` and `plan-review` requests can share code and incur charges. Reviews default to the diff or plan and explicit attachments. Without `--files`, a diff includes all eligible changes, even untracked files. Only use CLI `--full-project` with approval for the additional filtered checkout. Check [what gets sent](docs/reference.md#external-requests) before authorizing a request.

## Developing Agent Harness

Stable version tag pushes can [publish a release](docs/reference.md#publishing-a-release) after a fresh full matrix or verified reuse of a full manual run on the same commit. Manual runs always execute the full matrix and never publish. To test a branch, choose **Actions → Test → Run workflow**. The badge shows the last check on `main`.

On Windows run `python -X utf8 -B -m unittest discover -s tests` with Node.js available for offline CLI fixtures. On macOS and Linux run `make check` at the checkout root. See [current status](PROGRESS.md), [design decisions](docs/decisions.md) and [ideas](docs/plans/ideas.md).

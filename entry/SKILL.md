---
name: agent-harness
description: External review, plan-review and ask via CLI or API, engineering procedures and specialist memory (depth, plan, diagnose, verify, git-commit, handoff) plus direct read-only specialists (ah-reviewer, ah-plan-critic, ah-security-reviewer). Activate when working in opted-in repositories or when asked to plan, diagnose, review, verify, commit, or hand off work.
---

# Agent Harness

Resolve the real path of this file first (the installed skill is a symlink or a Windows junction). Locate the harness root (`AH_ROOT`) as the parent directory of this `entry/` folder.
Use `"<AH_ROOT>/bin/ah"` from this checkout for every CLI call. Replace `<AH_ROOT>` with the resolved absolute path. The installer leaves PATH unchanged.
In PowerShell replace every `"<AH_ROOT>/bin/ah"` prefix below with `& "<AH_ROOT>/bin/ah.ps1"`. If script policy prevents launching it, use `python.exe -I -B -X utf8 "<AH_ROOT>/bin/ah.py"`. In Git Bash use the Bash examples with forward slashes.
First read `../core/AGENTS.md` (relative to this `SKILL.md`) and the target project's own `AGENTS.md` / `REVIEW.md` if present.

Before your first update, apply the language rules in `../core/AGENTS.md` §2. Use `"<AH_ROOT>/bin/ah" language` when the hook supplied no preferences or the user requests a refresh.

## Core procedures (`../core/skills/`)

Open only the procedure needed for the current task (plus project `.harness/skills/<name>.md` when present):

- **`depth`** (`../core/skills/depth/SKILL.md`) — show the owner four concrete answers, capture the original idea, run idea_attack and show the revised idea before planning and separate optional proposals.
- **`plan`** (`../core/skills/plan/SKILL.md`) — multi-step features & plans in `docs/plans/`: depth, idea/plan critics and judge, visible model routing, fresh-context step execution, quick test + review of substantive steps, and one full check at the end.
- **`diagnose`** (`../core/skills/diagnose/SKILL.md`) — bugs, regressions, flakiness, or slowdowns of unknown cause: build a deterministic red command first, minimize, test ranked hypotheses, write a regression test before fixing.
- **`verify`** (`../core/skills/verify/SKILL.md`) — verification before claiming done: project check (`make check` or documented command), independent `ah-reviewer` diff review, and native browser UI verification loaded with `ui-reviewer` memory cards.
- **`git-commit`** (`../core/skills/git-commit/SKILL.md`) — task-owned atomic staging, Conventional Commits in project language, and task branch commits.
- **`handoff`** (`../core/skills/handoff/SKILL.md`) — end-of-session checkpoint: update `PROGRESS.md`, `docs/decisions.md`, `docs/plans/tech-debt.md`, and `docs/plans/review-misses.md`.

## Coordination

For planning and verification use `"<AH_ROOT>/bin/ah" route CLIENT TIER` at the project root (or read the settings directly). Apply `.harness/features.toml` for idea_attack, plan_attack, outside (external plan-review), second_opinion, acceptance and docs_sync. Explicit requests win. **auto** runs when applicable after announcing count and model, **manual** proposes the cost and waits for agreement, **off** skips unless asked. Never infer external sharing or paid-run approval from a setting. One consent can cover a whole plan unless project rules require it per run. Follow local restrictions, including .harness/review.json. Without a setting use the skill defaults.

Before each delegation show one short line with step, purpose, role, requested model/effort and count. Report result, actual model if confirmed, or label it inherited/unverified. Include any fallback. Use the native tool directly, passing the selected worker model when supported and available. Respect client override restrictions. Keep a fixed specialist profile separate from worker routing.

## Direct specialists

Invoke these native subagents directly whenever independent fresh-context analysis is needed:

- **`ah-reviewer`** — reviews diffs, audits modules and checks acceptance using `core/REVIEW.md`, project `REVIEW.md` and 65 memory cards. For a requirements-to-code comparison use `module audit` with `intent` and supply requirements and scope. For a diff give the goal, paths or commit range and unrelated edits to ignore.
- **`ah-plan-critic`** — attacks an idea or plan in `docs/plans/` in idea, plan or judge mode through 1–4 lenses (`data`, `ops`, `users`, `security`) backed by 34 architecture/ops memory cards. Give it: the plan path (or inline plan) and the requested lens(es).
- **`ah-security-reviewer`** — inspects authz, secrets, parsers, SSRF, and trust boundaries (or verifies prior audit findings) backed by 18 security cards.

For functional acceptance give ah-reviewer the criteria and observations, without implementation conclusions. For UI verification, sweep or audit use verify §3 in a browser-capable context. For targeted code search, context reading and test runs use native read-only tools or an explorer. Git stays with the coordinator.

## External opinions (on request)

Use `"<AH_ROOT>/bin/ah" review <provider> --task "<goal>" --files <paths>`, `plan-review <provider> PLAN` or `ask <provider> "<question>"` with codex, claude or agy. Reviews include full role memory by default. Review sends all eligible changes (including untracked) unless --files limits the diff. Plan review sends the plan and explicit attachments. Only add CLI --full-project with approval for a filtered checkout including concurrent work. Check [scope and temporary file access](../docs/reference.md#external-requests) before consent. --resume requires approval for all history including replies. Start fresh for narrower scope.

## Specialist memory CLI

From any terminal (or inside a specialist), query or inspect memory cards directly:

```bash
"<AH_ROOT>/bin/ah" cards <reviewer|plan-critic|security-reviewer|ui-reviewer> "<keywords>" [--tags tag1,tag2]
"<AH_ROOT>/bin/ah" memory search <role> "<query>"
"<AH_ROOT>/bin/ah" hit <role> <card_id> --note "caught missing field in PUT payload"
```

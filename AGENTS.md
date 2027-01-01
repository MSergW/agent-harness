# Developing Agent Harness

Use [entry/SKILL.md](entry/SKILL.md), [core/AGENTS.md](core/AGENTS.md) and [PROGRESS.md](PROGRESS.md) from this checkout. Run `./bin/ah` locally or `& ./bin/ah.ps1` in PowerShell. An installed profile can point to another release.

- Before asking for project details, check the code, tests, [decisions](docs/decisions.md) and similar implementations. For an idea use [depth](core/skills/depth/SKILL.md). Stop with evidence if the goal is already met.
- Follow [plan](core/skills/plan/SKILL.md) for multi-step changes. For new product decisions or uncertain ideas request an independent idea critique before drafting steps, then challenge the plan separately. Follow `.harness/features.toml` and `./bin/ah route CLIENT TIER`.
- Use ah-plan-critic, ah-reviewer and ah-security-reviewer in their assigned modes. When reviewing a profile, provide the source in core/agents and this checkout as the memory root. Report any gaps in independent verification.
- Use the relevant procedure for diagnosis, verification and handoff. Run `make check` or `python -X utf8 -B -m unittest discover -s tests` on Windows. Test client changes in a fresh session with a disposable project and isolated home.
- Keep proposals in [ideas](docs/plans/ideas.md) and completed work in [done](docs/plans/done/). Publish reusable examples and decisions. Keep raw experiments, private reports and identifying details outside version control. Never include local `_DOCS/` material in commits or external reviews.

## Finish a task branch

For an approved merge into `main`, follow the [cleanup checks](core/skills/git-commit/SKILL.md#5-retire-a-merged-task-branch) before merging. Pass `--delete-branch` on the initial GitHub merge and verify both remote and local removal afterward. The owner uses short-lived task branches. Keep shared branches and release tags.

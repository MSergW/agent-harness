# Changelog

[English](README.md) · [Українська](README.uk.md) · [Credits](CREDITS.md)

This history covers the public Agent Harness releases. The [earlier template](https://github.com/MSergW/agent-harness-template) has its own version history. Dates use UTC.

## [Unreleased](https://github.com/MSergW/agent-harness/compare/v2.10.0...main)

- [`plan-review`](docs/reference.md) can send one plan to a single reader with the owner's goal in a separate file (`--goal`), a custom assignment (`--brief`, `--no-cards`) and a chosen effort. It prints a digest of the evidence and the requested and reported model, and stops when the reported model differs.
- A [run report](docs/reference.md#run-reports) first created by `ah pr open` or with `--base` now lists the commits and external attempts since its base. A report created by `ah pr open` stays a draft until the coordinator closes it.
- [`ah pr open`](docs/reference.md#notices-before-pr-publication) stops before the push when the plan file is missing, and reports a review of a different range when the remote base is not fetched.
- The journal of external attempts stays out of external reviews when the memory folder is inside the project. On Windows `gh.exe` is found the same way as `git.exe`, never in the working directory.

## [2.10.0](https://github.com/MSergW/agent-harness/releases/tag/v2.10.0) — 2027-01-02

- The coordinator now keeps a [local report of each plan run](docs/reference.md#run-reports) without being asked. Commits and external attempts, including timeouts, are recorded automatically.
- [`ah pr open`](docs/reference.md#notices-before-pr-publication) pushes the reviewed commit, checks it on the remote and opens the PR in one command. A failed push or a different commit stops before the PR is created.
- PR notices for large changes show a file count per folder instead of failing.
- Acceptance starts only after missing observations are collected or marked. A signal counts as false only after the original scenario is repeated.

## [2.9.0](https://github.com/MSergW/agent-harness/releases/tag/v2.9.0) — 2027-01-01

- [Planned work](docs/reference.md#planning) now includes advance notices before each step and before opening or updating a PR. The Git procedure pins pushes to the checked commit.
- In dedicated macOS projects, [Claude Code coordination](docs/reference.md#automatic-step-preparation) can prepare assignments from a Markdown plan and show a window before each Agent call. This is opt-in. The coordinator remains responsible for authorization and [PR notices](docs/reference.md#notices-before-pr-publication).
- The first manual Test run on `main` can [reuse a verified PR matrix](docs/reference.md#continuous-integration) when both Git trees match. Use `force_full` for fresh checks.

## [2.8.1](https://github.com/MSergW/agent-harness/releases/tag/v2.8.1) — 2027-01-01

- On macOS, installing or adding Antigravity now grants [sandbox read access](docs/reference.md#antigravity-on-macos) to the CLI and language preferences. Updates preserve revoked permissions. To repair an existing installation, update to 2.8.1, close Antigravity and run `~/.local/share/agent-harness/bin/ah install --clients antigravity --dry-run` from outside the managed checkout. Review the paths and repeat without `--dry-run`.

## [2.8.0](https://github.com/MSergW/agent-harness/releases/tag/v2.8.0) — 2027-01-01

- [Performance checks](docs/plans/verification-examples.md#checking-a-performance-claim) pair each timing with the work completed in that trial. A faster export that drops required records fails even if a later run succeeds. Missing evidence leaves the result unverified unless a failure is already clear.
- For approved merges with [branch cleanup](core/skills/git-commit/SKILL.md#5-retire-a-merged-task-branch), the agent requests deletion during the initial GitHub merge and checks the remote and local branches separately. If the remote branch remains, a cleanup push requires the original reviewed commit.

## [2.7.0](https://github.com/MSergW/agent-harness/releases/tag/v2.7.0) — 2026-12-31

- [Project check results](docs/plans/verification-examples.md#aggregating-project-checks) now distinguish complete success from disclosed exclusions. A missing required check blocks plan closure and PR creation even when the command exits successfully.
- When a branch changes check scope or the reporter is in doubt, [verification](core/skills/verify/SKILL.md#1-project-automated-check-layers-12) requires independent execution evidence for the approved scope. Each uncovered path keeps its reason.
- [Reuse completed checks and independent reviews](core/skills/verify/SKILL.md#reuse-current-evidence) when their evidence still matches the current inputs and criteria. Recheck missing, incomplete or stale evidence and account for interrupted retries.

## [2.6.0](https://github.com/MSergW/agent-harness/releases/tag/v2.6.0) — 2026-12-31

- CLI `review` and `plan-review` now omit the project copy by default. Supply specific context with `--context` or obtain separate approval for CLI `--full-project`. All CLI resumes now use the review environment allowlist, including older sessions. Check [what gets sent](docs/reference.md#external-requests), especially when reviewing all changes or resuming an old conversation.
- After critique, the coordinator checks each original acceptance criterion against a concrete step before work starts, including who can see a failure. See the [import example](docs/plans/verification-examples.md).
- Reviewers check uncertain test coverage in a disposable copy. Closing a defect requires comparable observations before and after the change.

## [2.5.0](https://github.com/MSergW/agent-harness/releases/tag/v2.5.0) — 2026-12-31

- **One consent for a second opinion.** When `second_opinion` is enabled and may apply, the agent asks once in the [plan decision round](core/skills/plan/SKILL.md#challenge-assumptions). A new session confirms the approval once. The question names the provider, steps, material, transport, charges and attempt limit. Anything outside those terms needs new consent. A refusal holds for the whole plan. Project rules that require consent per run still apply.
- **Parallel steps.** A plan can mark independent steps with disjoint files as `[parallel]`. Workers edit only their declared files. The coordinator edits shared documents and stages files. Other steps [run in order](core/skills/plan/SKILL.md#execute-or-resume).
- UI checks record the applicable cards and a probe for each before the first browser action. A probe without observation is reported as `NOT CHECKED`.
- Workers search documents for the behavior they change, update what the step makes false or incomplete and report which documents they checked.
- These are instructions for the agent, not enforced checks. Their effect in a live client session has not been measured. After updating, start a fresh session to load them. An unfinished plan will report a changed procedure fingerprint.

## [2.4.0](https://github.com/MSergW/agent-harness/releases/tag/v2.4.0) — 2026-12-31

- **New Git defaults.** When you request implementation, the agent can commit checked work and push its own task branch without asking again. Plan steps also require independent review. The agent can open a pull request once the entire plan is implemented and verified.
- The [Git procedure](core/skills/git-commit/SKILL.md#1-check-authority) requires a verified destination and one matching branch, without force or tags. PR approval, auto-merge, merges, shared branch updates, tags, releases and deployments still require explicit approval.
- To keep changes local, ask for local commits only or leave the work uncommitted. Stricter project rules still apply. Updating Agent Harness leaves project instructions and client permissions unchanged.

## [2.3.2](https://github.com/MSergW/agent-harness/releases/tag/v2.3.2) — 2026-12-31

- Windows CI runs the full offline suite with two workers. In [nine benchmark runs](docs/plans/done/ci-2.3.2.md#step-3-results), the median Windows job time fell from 228 to 146 seconds with matching test outcomes. Linux and macOS keep sequential discovery.
- The [Windows CI report](docs/reference.md#continuous-integration) lists the ten slowest tests and module totals. The workflow warns after three minutes and flags runs over five minutes for investigation. Timing warnings preserve the test result.

## [2.3.1](https://github.com/MSergW/agent-harness/releases/tag/v2.3.1) — 2026-12-31

- Updates tolerate ordinary untracked `.DS_Store`, `Thumbs.db` and `desktop.ini` files in the managed worktree. If Finder metadata blocks the updater in 2.3.0, [upgrade with the verified standalone archive](docs/reference.md#upgrading-from-230).
- Version tag pushes can reuse a verified full manual test run on the identical commit in the same repository and workflow. Missing or incomplete evidence triggers all matrix jobs. Manual runs always test and never publish.

## [2.3.0](https://github.com/MSergW/agent-harness/releases/tag/v2.3.0) — 2026-12-31

- [Install one shared checkout](README.md#install) with `ah-bootstrap.pyz`. Preview with `ah update --dry-run`, use `ah update` for the latest stable release or pin a version with `ah update 2.2.0`. Keep the archive for [recovery](docs/reference.md#update-and-recovery).
- **Upgrading from an older layout?** Follow the [migration guide](docs/reference.md#migrate-a-versioned-installation) before installing. The bootstrap leaves existing version directories untouched.
- Publish a GitHub Release from the matching changelog section after all version tag checks pass. Manual runs only test the selected revision.
- Added five `ask` recipes and [offline examples](experiments/archive/README.md) for comparing agent behavior.
- Run CI on version tag pushes and manual requests. The README badge shows the last check on main.
- Documented cleanup of completed task branches after a verified merge.

## [2.2.0](https://github.com/MSergW/agent-harness/releases/tag/v2.2.0) — 2026-12-31

- Configure replies, progress updates and delegated tasks independently. SessionStart now preserves partial preferences even when `reply` is absent. Inspect them without hooks using [`ah language`](docs/language.md).
- Browse the [specialist catalogue](specialists/README.md), [memory guide](docs/specialist-memory.md) and [six procedures](core/skills/README.md).

- CI replaces superseded branch runs, skips duplicate tag pushes and requests one retry when GitHub confirms it could not assign a runner. Both READMEs show the status of the latest push to main.
- Added a worked example, project history and [acknowledgements](CREDITS.md).

## [2.1.0](https://github.com/MSergW/agent-harness/releases/tag/v2.1.0) — 2026-12-31

- Added native Windows support for Git Bash, Windows PowerShell 5.1 and PowerShell 7. A directory junction lets users install on NTFS without symlink privileges or WSL.
- Added private Windows storage for conversations and temporary review data, Windows file locks and UTF-8 hook output. The command guard recognizes common PowerShell paths.
- Added offline CI on Linux, macOS and Windows, including separate shell checks.
- [Upgrading from 2.0.0](https://github.com/MSergW/agent-harness/blob/v2.1.0/docs/reference.md#upgrading-from-200) covers relinking the skill and refreshing generated profiles and optional hooks.

## [2.0.0](https://github.com/MSergW/agent-harness/releases/tag/v2.0.0) — 2026-12-31

- First public release of the shared installation for Codex, Claude Code and Antigravity. Projects keep their own instructions, checks and approval rules.
- Introduced six procedures from initial investigation through handoff, three specialist profiles and 140 searchable review cards.
- Included optional startup context, shell checks and external consultations through the CLI or API.

# Agent Harness

## Current state

Use the [standalone installer](README.md#install) for one shared checkout. Preview updates with `ah update --dry-run`. Existing version directories require a [one-time migration](docs/reference.md#migrate-a-versioned-installation).

Use [the language guide](docs/language.md) to check preferences with or without hooks. Browse [specialists](specialists/README.md), [memory](docs/specialist-memory.md) and [procedures](core/skills/README.md).

The shared skill, three specialist profiles and six procedures can run without project hooks. The optional CLI provides local memory search and external review tools.

## Verification

GitHub Actions runs the offline suite on Linux, macOS and Windows. New version tags [publish a release](docs/reference.md#publishing-a-release) after the full matrix passes. Run `make check` locally or `python -X utf8 -B -m unittest discover -s tests` on Windows with Node.js on PATH. Use a temporary home for installation tests. Check actual client discovery in a fresh session before relying on an installed profile.

The [adaptive execution experiment](docs/plans/done/adaptive-execution.md) added [aggregate check outcomes](docs/plans/verification-examples.md#aggregating-project-checks) to verification and plan closure. The journal and evidence trials ran locally with synthetic inputs. Production routing and the installed CLI are unchanged.

In [2.8.1](CHANGELOG.md#281--2027-01-01), the [macOS Antigravity installer](docs/plans/done/antigravity-language.md) adds sandbox read rules on explicit installation or repair. A clean-home test matched all four rules from a live session. A separate model request in the temporary home required login.

[2.9.0](CHANGELOG.md#290--2027-01-01) adds [step and PR notices](docs/reference.md#planning), pushes pinned to the checked commit and [optional Claude project windows](docs/reference.md#automatic-claude-project-notices) on macOS. A [five-step trial](docs/plans/done/procedure-control-2.9.md#five-step-session-evidence) covered implementation, review, repair and a local PR draft in one ordinary Claude session.

The [final rollout](docs/plans/done/procedure-control-2.9.md#final-independent-acceptance) at `706899e` covered 15 conversations in 30 turns. All three clients passed both notice boundaries in all five cases. Five real Claude workers each had an observed assignment window before start. Every simulated PR matched its verified range. The reviewer had seen prior cycle results. Shared profiles, simulated publication and the dedicated Claude project limit the conclusion.

The [first manual Test on `main`](https://github.com/MSergW/agent-harness/actions/runs/53188374869) reused all four [PR matrix jobs](https://github.com/MSergW/agent-harness/actions/runs/53182724684/attempts/3) because `bc6895a` and `5fa4308` share the same Git tree.

[2.10.0](CHANGELOG.md#2100--2027-01-02) removes manual work found in two 2.9.0 runs. It adds automatic [run reports](docs/reference.md#run-reports) and [`ah pr open`](docs/reference.md#notices-before-pr-publication). The [full matrix](https://github.com/MSergW/agent-harness/actions/runs/53300087133) passed on `ceaa31f`, and the PR for that commit was opened with the new command.

## Next

Use the next ordinary plan in a real project as the [2.10 trial](docs/plans/run-reports-2.10.md#done-when). Check that its report appears without a request, including from a live Codex session.

The [whole-plan review](docs/plans/whole-plan-review.md#pilot-observations) on `task/whole-plan-review` ran one live round with two separate readers on the 2.10 plan. Five confirmed defects and two accepted changes from it are merged. Paired dispatch is dropped. Procedure integration, Step 6, waits for the owner. Any additional external request requires fresh approval.

Check the [tree reuse summary](docs/plans/done/ci-tree-reuse.md) on the next release tag. The [CI reference](docs/reference.md#continuous-integration) describes how to force a fresh matrix.

[2.8.0](CHANGELOG.md#280--2027-01-01) adds [paired performance checks](docs/plans/done/performance-evidence.md) and [branch cleanup verification](core/skills/git-commit/SKILL.md#5-retire-a-merged-task-branch). A fresh Codex session evaluated synthetic exports with the skill explicitly loaded. Automatic skill selection and live provider compatibility remain unverified. The [local reader](docs/plans/run-discipline.md#local-reader-follow-up) remains experimental.

The [Windows CI trials](docs/plans/done/ci-2.3.2.md#step-3-results) measured a median of 146 seconds with two workers versus 228 seconds with sequential discovery. Windows now uses two workers. See the [CI reference](docs/reference.md#continuous-integration) for timing thresholds and serial diagnostics.

See [ideas](docs/plans/ideas.md), [decisions](docs/decisions.md) and the [research notes](docs/plans/done/research-k20.md). Ideas are proposals, not active assignments.

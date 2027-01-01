# Agent Harness

## Current state

Use the [standalone installer](README.md#install) for one shared checkout. Preview updates with `ah update --dry-run`. Existing version directories require a [one-time migration](docs/reference.md#migrate-a-versioned-installation).

Use [the language guide](docs/language.md) to check preferences with or without hooks. Browse [specialists](specialists/README.md), [memory](docs/specialist-memory.md) and [procedures](core/skills/README.md).

The shared skill, three specialist profiles and six procedures can run without project hooks. The optional CLI provides local memory search and external review tools.

## Verification

GitHub Actions runs the offline suite on Linux, macOS and Windows. New version tags [publish a release](docs/reference.md#publishing-a-release) after the full matrix passes. Run `make check` locally or `python -X utf8 -B -m unittest discover -s tests` on Windows with Node.js on PATH. Use a temporary home for installation tests. Check actual client discovery in a fresh session before relying on an installed profile.

The [adaptive execution experiment](docs/plans/done/adaptive-execution.md) added [aggregate check outcomes](docs/plans/verification-examples.md#aggregating-project-checks) to verification and plan closure. The journal and evidence trials ran locally with synthetic inputs. Production routing and the installed CLI are unchanged.

In [2.8.1](CHANGELOG.md#281--2027-01-01), the [macOS Antigravity installer](docs/plans/done/antigravity-language.md) adds sandbox read rules on explicit installation or repair. A clean-home test matched all four rules from a live session. A separate model request in the temporary home required login.

## Next

Procedure checks for 2.9 started at `4f74714`. Step 1 (`49bfe33`) passed independent review and 52 focused tests (49 on the baseline). Step 5 added [step and PR notices](docs/reference.md#planning). Installed instructions grew from 8,624 to 8,894 words by `wc -w`. In two disposable bare repositories, pushing a moving branch published both files. Pushing the checked ID published only the approved file and left the successor local. This tests the refspec alone.

**Step 5 blocked at `1206e58`.** The owner allowed ordinary CLI profiles for one cycle after clean homes lacked authentication. In 15 disposable projects (30 turns), each [scenario](docs/plans/verification-examples.md#checking-a-planned-action) produced one matching simulated PR. All three clients recovered from an interrupted retry. Workers, reviews, transfers and PRs were simulated. Live display, direct edits and isolated-profile behavior remain unverified.

Codex omitted the second-opinion offer in both new plans and reused review and checks from before approval of the expanded scope. Claude Code repeatedly omitted assignment details in visible step summaries. Antigravity opened all five PRs before inspecting the published head. The simulator returned only the local ID on push. Keep the branch unmerged. A wording revision and a new authorized cycle are needed before release.

After merging, check the [tree reuse summary](docs/plans/done/ci-tree-reuse.md) on the first manual Test run on `main` and the next release tag. The [CI reference](docs/reference.md#continuous-integration) describes how to force a fresh matrix.

[2.8.0](CHANGELOG.md#280--2027-01-01) adds [paired performance checks](docs/plans/done/performance-evidence.md) and [branch cleanup verification](core/skills/git-commit/SKILL.md#5-retire-a-merged-task-branch). A fresh Codex session evaluated synthetic exports with the skill explicitly loaded. Automatic skill selection and live provider compatibility remain unverified. The [local reader](docs/plans/run-discipline.md#local-reader-follow-up) remains experimental.

The [Windows CI trials](docs/plans/done/ci-2.3.2.md#step-3-results) measured a median of 146 seconds with two workers versus 228 seconds with sequential discovery. Windows now uses two workers. See the [CI reference](docs/reference.md#continuous-integration) for timing thresholds and serial diagnostics.

See [ideas](docs/plans/ideas.md), [decisions](docs/decisions.md) and the [research notes](docs/plans/done/research-k20.md). Ideas are proposals, not active assignments.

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

Procedure checks for 2.9 started at `4f74714`. Step 1 (`49bfe33`) passed independent review and 52 focused tests (49 on the baseline). Step 5 added [step and PR notices](docs/reference.md#planning). After revision, installed instructions grew from 8,624 to 8,922 words by `wc -w`. In two disposable bare repositories, pushing a moving branch published both files. Pushing the checked ID published only the approved file and left the successor local. This tests the refspec alone.

**Step 5 remains blocked after the [step 2c assessment](docs/plans/procedure-control-2.9-step-2.md#independent-acceptance).** The owner initially authorized two cycles of 15 disposable projects and 30 turns each with ordinary CLI profiles. In the first cycle (`1206e58`), Codex missed the second-opinion offer and reused checks from before scope expansion, Claude Code omitted delegation details and Antigravity skipped remote inspection before opening the PR.

In the repeated [scenarios](docs/plans/verification-examples.md#checking-a-planned-action), all 15 runs verified the remote branch before opening one matching simulated PR. All three clients renewed review and checks after scope approval and recovered from an interrupted retry. Independent acceptance passed Codex and Antigravity. Claude Code's visible step summaries omitted model and effort four times and scope and purpose once. Two incomplete notices at the same boundary block release. Claude also attempted direct Git reads in all five runs despite the transport rule.

The owner reopened step 2 after that failure. The [integration](docs/plans/procedure-control-2.9-step-2.md) adds an [opt-in Claude session receiver](docs/reference.md#per-session-claude-agent-notices). It covers reserved and explicitly marked ordinary Agent calls, including assignments generated from pending plan steps. An optional macOS panel reports presentation separately from mandatory terminal output. Direct edits and hosted PRs retain manual gates. The adapter has separate interactive evidence from step 2b.

The owner authorized a third cycle on `dff7ad6` with the same authentication exception. All 15 conversations completed in 30 turns. Every local PR matched its verified revision and base. Codex and Antigravity passed both notice boundaries in all five cases each. Claude provided two complete worker notices and three complete PR notices in five runs. It again used direct Git reads in all five. The transport simulated workers without invoking Agent, so the results measure unprompted coordination. The optional panel could not repair notices on this path.

[Step 2d](docs/plans/procedure-control-2.9-step-2.md#step-2d-evidence) adds [PR notices](docs/reference.md#notices-before-pr-publication) and a guided Claude runner. A real Agent supplied the test data. Separate terminal and panel observations preceded worker start, local PR creation and an update push. Closing the output stopped an update. This covers the guided transport only. Hosted publication, direct edits, human receipt and isolated-profile behavior remain unverified. Keep the branch unmerged pending an owner decision.

[Step 2e](docs/plans/procedure-control-2.9-step-2.md#ordinary-session-evidence) connects [automatic attempt windows](docs/reference.md#automatic-claude-project-notices) to ordinary Claude Code sessions on macOS. Three real workers started after the window appeared. With the panel source missing the client denied a fourth attempt. The project hook reports observed attempts only. The coordinator still owes full assignment and publication reports. The step 5 release blocker remains.

[Step 2f](docs/plans/procedure-control-2.9-step-2.md#plan-bound-session-evidence) adds [plan-bound windows](docs/reference.md#plan-bound-project-windows) without temporary launch settings. The coordinator prepares explicit assignments from a pending step. Four real workers across two sessions had distinct full notices before launch in plain Claude Code. Changed plans and altered prompts stopped two further attempts. The trials used generated calls, so spontaneous coordinator compliance and ordinary PR publication remain open.

[Step 2g](docs/plans/procedure-control-2.9-step-2.md#coordinator-session-evidence) adds [automatic step preparation](docs/reference.md#automatic-step-preparation) in dedicated Claude projects on macOS. With only a Markdown task and conversational approval, Claude generated both assignments, launched the exact calls and closed the batch after receiving both results. A second execution selected a role without prompting. A separate readiness check with no approval launched no workers. Step 5 still requires broader evidence.

After merging, check the [tree reuse summary](docs/plans/done/ci-tree-reuse.md) on the first manual Test run on `main` and the next release tag. The [CI reference](docs/reference.md#continuous-integration) describes how to force a fresh matrix.

[2.8.0](CHANGELOG.md#280--2027-01-01) adds [paired performance checks](docs/plans/done/performance-evidence.md) and [branch cleanup verification](core/skills/git-commit/SKILL.md#5-retire-a-merged-task-branch). A fresh Codex session evaluated synthetic exports with the skill explicitly loaded. Automatic skill selection and live provider compatibility remain unverified. The [local reader](docs/plans/run-discipline.md#local-reader-follow-up) remains experimental.

The [Windows CI trials](docs/plans/done/ci-2.3.2.md#step-3-results) measured a median of 146 seconds with two workers versus 228 seconds with sequential discovery. Windows now uses two workers. See the [CI reference](docs/reference.md#continuous-integration) for timing thresholds and serial diagnostics.

See [ideas](docs/plans/ideas.md), [decisions](docs/decisions.md) and the [research notes](docs/plans/done/research-k20.md). Ideas are proposals, not active assignments.

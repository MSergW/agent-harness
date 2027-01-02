# Fix five defects found in the 2.10 run report and PR command

**Approved by the owner on 2027-01-02. Standard.** Base `a6165a2` (2.10.0), branch `task/run-report-fixes`, procedure fingerprint `77e6f4caf642846f`.

## Goal

A live review of the [2.10 plan](run-reports-2.10.md) by two external readers was checked against the code. Five defects were confirmed locally. Each already produces a wrong result or repeats a failure recorded in 2.10. Fix these five and nothing else.

The rule of 2.10 stays: a problem nobody has met gets no check, no guard and no test.

## What is wrong and what changes

| Confirmed | Evidence | Change |
|---|---|---|
| A report first created by `ah pr open` is marked final with no commits, no attempts and an empty template. A late `ah report --base` restores commits but shows no attempts | Reproduced on `a6165a2` | Step 1 |
| `ah pr open` checks the plan path only after the push and the PR exist. It lists changed files before comparing the reviewed range, so a base that is not fetched gives a raw Git error | Read in `core/scripts/pr.py` | Step 2 |
| Nothing runs `ah report` or `ah pr open` through `ah.ps1`. The Python tests start `ah.py` directly on Windows. 2.10 recorded that input never arrived through the PowerShell launcher | Read in `tests/cli_support.py` and `tests/smoke.ps1` | Step 3 |
| The trial criteria of 2.10 omit two of its own observed cases: external attempts in the report, and a signal closed after the scenario changed | Read in the 2.10 plan | Step 4 |
| The 2.10 plan says real GitHub was not checked, while the progress file says the PR was opened with the command. The commit procedure does not mention `--base` | Read in both files | Step 4 |

## Not in this plan

The same review raised other items. Each needs the owner's decision or an observation first, so none is fixed here.

- **Owner decisions:** the attempt journal travelling when the memory folder is redirected into the project, no recheck of the remote after the notice, the `gh.exe` lookup on Windows, attempts selected by branch, and who merges reports across projects.
- **Needs a live session:** writing the report and the journal from Codex and Antigravity sandboxes, and how a Gemini timeout is logged.
- **Nobody met the case:** commit subjects with confidential text, `gh` choosing another repository, a damaged journal row, `--panel` on Windows, a single-quoted path to `ah`, one plan name in two worktrees.

## Depth

1. **Beyond the request.** Nothing is added. The strongest candidate was selecting attempts across branches, and that changes an approved rule, so it waits for the owner.
2. **Evidence checked.** Probes on `a6165a2`: a fresh `refresh(final=True)` gives `status=final`, "Commits: none" and an empty template. `pr.py` and the tests were read. Native Windows was not run.
3. **Reuse.** `pr.py` already holds the verified remote base and `run_report.refresh` already accepts `base`. The fixtures in `tests/test_pr.py` and `tests/test_run_report.py` cover both paths and only lack assertions.
4. **Proof.** The PR test shows the real commit subjects in the new report. A wrong plan path leaves the remote branch and the `gh` log untouched.

## Decisions

The owner chose both on 2027-01-02 after the plan critique.

- **A late report takes attempts from its base.** When a new report gets a base, its attempt window starts at that base commit's time in UTC. The header already stores the start, so later refreshes keep it. Selection by project and branch stays. This replaces the 2.10 wording "since it was created" for late reports. A reused branch name can bring in older attempts, and attempts made before a base that moved forward are missed.
  Original choice → counterexample → revision: a line stating the gap → the line vanished on the next refresh and the owner still had to reconstruct attempts by hand → start the window at the base.
- **A report first created by `ah pr open` is a draft.** The coordinator fills it in and closes it with `ah report PLAN --final`. An existing report is finalized as in 2.10.
- **The 2.10 trial gains two conditional observations.** This changes the "Done when" list of an approved plan.
- **No new command, option or file.** The changes are an argument, a reordered check, a start time, one status rule, tests and wording.
- **The six procedure files** grow by at most 100 bytes from 38,522, checked with `wc -c core/skills/*/SKILL.md`.

One independent plan critic reviewed the draft and made eight findings. All were applied. It also showed that an explicit `--base` must keep correcting an existing report, that one planned check would pass with the defect present, and that a planned check of the report header answered no observed case and was removed.

## Steps

- [x] 1. [standard] Give a late report its real base, its attempts and a draft status. Review: ah-reviewer.
  Done: ah-reviewer OK on the first pass. The PR test and the late-attempt test fail on the old code. Attempts in a report created through `ah pr open` have no test of their own. They use the code tested through `ah report --base`.
  In `core/scripts/pr.py` pass the verified remote base to the report only when no report exists, and save that new report as a draft. In `core/scripts/run_report.py` start the attempt window of a new report at its base commit's time when a base is given. An explicit `ah report --base` keeps correcting an existing report as today.
  Check: `tests/test_pr.py` starts without a report and asserts the commit subjects and `status=draft`, and with an existing report asserts `status=final`. `tests/test_run_report.py` asserts that an attempt made after the base and before a late report appears in it and stays after a second refresh, and that `--base` still corrects an existing report.

- [x] 2. [standard] Stop `ah pr open` before it publishes. Review: ah-reviewer.
  Done: ah-reviewer OK on the first pass with no findings. Both new tests fail on the old code.
  In `core/scripts/pr.py` compare the reviewed range with the remote base and local head before listing files. Check that the plan file exists beside the existing body-file check.
  Check in the existing temporary repository: a wrong `--plan` leaves the remote branch unchanged and the `gh` log empty. Advance remote `main` from a second clone, so the commit is absent locally, and assert the range message.

- [x] 3. [light] Run both commands through the PowerShell launcher. Review: ah-reviewer.
  Done: the new lines pass under PowerShell on macOS through a stand-in launcher. The Windows job has not run them, so this step is NOT CHECKED on `ah.ps1`.
  In `tests/smoke.ps1`, from the checkout, run `ah report` on a plan file whose name contains spaces and `$` and compare the file name in the printed path. Run `ah pr open --help` as a start check.
  Check: the Windows job runs both lines. Until it does, this step is NOT CHECKED.

- [x] 4. [light] [full-check] Correct the wording. Review: ah-reviewer over the whole change.
  Done: ah-reviewer blocked once on a Cyrillic file name in the smoke test that fails under a non-UTF-8 console code page. Second review OK. `make check` passes and the procedures grew by 63 bytes. Not checked: the real `ah.ps1` on Windows, real GitHub, `--panel`.
  In the 2.10 plan add the two conditional trial observations and append to the "Not checked" note that the PR for `ceaa31f` was later opened with the command. Native Windows and `--panel` stay not checked. In `docs/reference.md` describe the late report and the stop on a wrong plan path. In `core/skills/git-commit/SKILL.md` mention `--base` for a target other than `main`. Update the changelog. Run `make check` once and the byte count.

## Acceptance

1. Starting without a report, `ah pr open` leaves a draft report that lists the commits of the PR and the attempts made since the base. A second refresh keeps both.
2. With an existing report, `ah pr open` marks it final as before.
3. With a mistyped `--plan`, `ah pr open` stops with a message, and the remote branch and GitHub are unchanged.
4. With a remote base that is not fetched, `ah pr open` gives the range message.
5. The smoke job fails if a plan name with spaces or `$` is altered on the way to `ah report`.
6. `make check` passes and the size limit holds.

Not covered: native Windows beyond the smoke job, and real GitHub.

# 2.10 · Remove the manual work found in the 2.9 runs

**Approved by the owner on 2027-01-02. Standard.** Base `c3d23bf` (2.9.0), branch `task/run-reports-2-10`.

## Goal

Agent Harness exists to automate the owner's routine. Two real 2.9.0 runs, five steps each, showed what is still done by hand or went wrong. 2.10 fixes those cases and nothing else.

**Rule for this plan.** Every change names the observed case it fixes. A problem nobody has met gets no check, no guard and no test. If it happens later, a run report will show it and it can be fixed then.

## What happened and what changes

| Observed in the 2.9 runs | Change |
|---|---|
| The owner sent a prompt to each project chat, then collected and merged the reports by hand | Step 1. The report writes itself into one local folder |
| External attempts (one timeout at 240 s, a retry, duplicates) were reconstructed from chats | Step 1. `ah` records each attempt |
| A PR first opened on an old commit. Push and PR creation were joined in one shell line and zsh altered `$SHA:refs`. An earlier v4 run also lost commits to zsh variable handling | Step 2. One command without shell text |
| Acceptance stopped at 4/5 in one run and needed a second pass in the other because an observation was missing | Step 3. Get missing observations before acceptance |
| Two signals were called false after the action or the data had been changed | Step 3. The original signal stays open |

**Seen, no change.** One notice came three seconds late and UI card IDs were not recorded in advance. Rules for both exist, so another rule would not help. A project required approval of its new plan, which is that project's choice. A light probe missed the SQLite delay, but the ordinary review caught it. The coordinator saved four critic messages to files for the judge. That was its own choice, the harness does not require files, and the owner did nothing. One Gemini timeout does not justify a higher general limit.

## Decisions

- **Follow v4 where it worked.** It kept one Markdown file per plan in one private folder, `<project>-<id>--<plan>.md`, with a draft or final mark and a `done/` folder for reports already studied. That produced 16 reports across four projects. Keep the format. No event database, machine-readable record, run IDs or recovery protocol.
- **Same folder for everyone.** `~/.agent-harness/run-reports/`, next to the existing `ask` folder. No setup, questions or personal paths. The owner confirmed this on 2027-01-02.
- **Two protections stay.** Reports are written outside Git, and they contain no secrets, customer data or raw logs. Both follow existing project rules.
- **The report is not proof.** `ah` fills in what it can see itself (commits, versions, external attempts). The coordinator writes the rest and marks anything without evidence as unknown. [Run discipline](run-discipline.md) showed that a journal kept only by hand has gaps, so `ah` records its own facts. The report call sits beside actions the coordinator already performs, and `ah pr open` makes the last one itself. After an interruption the report shows the last saved state.

Removed from the first draft: destination choices and consent versions, additional copies and revocation, directory handle checks, lock handling, downgrade tests, report revisions, continuation history, recovery by run ID and a separate three-client trial. None of them answers an observed case.

## Steps

- [x] 1. [standard] Write the run report automatically. Review: ah-reviewer.
  Codex result: `codex sandbox` with workspace-write refuses writes to the report folder. The owner's Codex sessions use on-request approval with automatic review, so the procedure asks for approval for this command and the client settings stay unchanged. A live Codex session has not confirmed this yet.
  Add `ah report PLAN [--final]` in `core/scripts/run_report.py`. It creates or refreshes the file and prints its path. It owns one facts block: project, plan, branch, Harness version, commits since Base, external attempts. Text written by the coordinator below that block is never touched. New files start with the v4 questions: conditions, numbers, each BLOCK with its cause, obstacles, earlier obstacles, useful and useless rules, not checked, up to three proposals.
  Take the project ID from the Git common directory, so worktrees of one project share it.
  Record external attempts around the single `ask()` call in `core/scripts/ask.py`, which all three commands use: project, branch, provider, purpose, start, duration, limit and outcome, including a timeout. Do not store the question or answer. The report selects attempts by project and branch since it was created.
  The plan procedure calls it when the plan is recorded, when a step is ticked and at closure. Later PR feedback refreshes the same file. If saving fails, show the report in chat and continue.
  Check: refreshing keeps coordinator text, a timed-out stand-in appears in the facts, two worktrees share the project ID, nothing appears in `git status`.
  Done: ah-reviewer blocked once because Python 3.9 recorded an API timeout as a failure. Fixed with a test, second review OK. 43 focused tests pass.

- [x] 2. [standard] Open a PR with one command. Review: ah-reviewer.
  Add `ah pr open` in `core/scripts/pr.py`. The coordinator supplies the plan, title, body, reviewed range, check result and gaps as plain options. The command fills in the commits and files of the existing `ah notice pr` declaration itself. It pushes the reviewed commit, reads the remote branch back, prints the notice, creates the PR, confirms its head and finalizes the run report. Any failed push or mismatch stops before creation. Arguments go to Git and `gh` as lists, without a shell.
  Use it in git-commit for new PRs only. Permissions are unchanged. Add the command to the pattern in `core/hooks/attempt.py` so that the existing Claude window still appears.
  Check in a temporary repository with a stand-in for `gh`: a rejected push and an old remote head create no PR, and the normal case creates one on the reviewed commit.
  Done: ah-reviewer blocked once. A long file list did not fit the notice, and JSON on stdin never arrived through the PowerShell launcher. Large changes now show folder counts, and plain options replaced the JSON. Second review OK. Not checked: native Windows, real GitHub, `--panel`. Later the PR for `ceaa31f` was opened on GitHub with this command. Native Windows and `--panel` stay not checked.

- [x] 3. [light] Change two lines in the verify procedure. Review: ah-reviewer.
  In §4 the coordinator gets missing observations before sending criteria to acceptance. Today the text only asks to name them. Add that if the action, data or timing changed on a repeat, the original signal stays open until the original scenario is repeated.
  Done: reviewed together with step 2, OK.

- [x] 4. [light] [full-check] Update the reference, changelog and progress. Run `make check` once. Review: ah-reviewer over the whole change.
  Done: the final review found one wrong description of `--base`, now corrected. The full check result is in the PR. The trial below is still open.

## Done when

The next ordinary plan in a real project is the trial. No synthetic run is needed.

1. Its report is in the folder without a request from the owner. If the session was interrupted, the last saved state is there.
2. The owner copies nothing between project chats.
3. The PR opens on the reviewed commit the first time.
4. Every acceptance criterion has an observation or an explicit gap before acceptance starts.
5. If the run makes external attempts, each one, including a timeout or a retry, is in the report.
6. If a signal is disputed, it stays open until the original action, data and timing are repeated.

Observations 5 and 6 were added on 2027-01-02 by the [fix plan](run-report-fixes.md). They apply only when the run meets the case. That plan also changes the attempt window of a late report and leaves a report first created by `ah pr open` as a draft.

What the trial does not exercise stays open. Its report decides what goes into the next version.

The external review of a whole plan is separate work. It also edits `ask.py`, so whichever branch merges second reconciles that file.

## Critique

One independent critic reviewed this version and made nine numbered findings. All were applied. The main changes: the critic-to-judge step was removed because it saved the owner no work, attempts are matched by project and branch, and `ah pr open` takes the review and check results from the coordinator. Writing from a Codex sandbox was checked first in step 1.

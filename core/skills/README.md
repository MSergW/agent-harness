# Choosing a procedure

The installer registers one skill, [agent-harness](../../entry/SKILL.md). Describe your task in chat or name one of the six procedures below. For an independent opinion on an idea, plan or change, see the [read-only specialists](../../specialists/README.md).

| When you need to… | Try asking | Evidence to expect |
| --- | --- | --- |
| [Explore an idea](depth/SKILL.md) | “Do we need a retry button for failed imports? Stop before planning.” | A trace of what happens after a timeout, existing retry logic, and the smallest gap, if any. |
| [Plan a change](plan/SKILL.md) | “Draft a plan for retrying imports without duplicating rows.” | Ordered steps with files, checks and review assignments. An acceptance case shows how to count rows after two attempts. |
| [Diagnose a bug](diagnose/SKILL.md) | “Find and fix the duplicate rows we get after a timeout.” | A repeatable failure, a probe that isolates the cause, and a regression test that fails before the fix and passes afterward. |
| [Verify a result](verify/SKILL.md) | “Check retries in the browser as an importer and as a viewer without import rights.” | Check results, review findings and observed outcomes for both roles. Each outcome gets a PASS, FAIL or NOT CHECKED with evidence or a reason. |
| [Commit a change](git-commit/SKILL.md) | “Commit the retry fix and its test. Leave my layout edits alone.” | The short commit ID and subject, plus confirmation that the layout edits remain unstaged. |
| [Hand off work](handoff/SKILL.md) | “Record where we stopped so the next session can finish testing retries.” | A checkpoint in `PROGRESS.md` with the current commit, pending edits, last check, untested cases and next action. |

## Scope and approvals

For a known local fix, skip exploration and planning and verify the result. A draft-only request stops at the plan. Optional additions need your agreement. For a read-only handoff, ask for the checkpoint in chat.

Before each planned step, the agent tells you what it will do, what approval covers it and how external review was handled. For delegated work it gives the role, count, requested model and effort. For direct edits it identifies its own model and explains the choice. A notice cannot replace required approval.

When you request implementation, the agent can commit checked work and push its own task branch without asking. Plan steps also need independent review before commit. Before opening or updating a pull request, the agent finishes verification of the whole plan and reports the head, files, review, latest check and any gaps. For a new PR this report follows verification of the published branch. For an existing PR it precedes the push that updates it. Your instructions and stricter project rules take priority. Say “leave changes uncommitted” or “commit locally only” to limit the work.

PR approval, auto-merge, merges, updates to shared or default branches under any name, tags, releases and deployments each require your explicit approval. Project settings can automate review steps. Sharing with external reviewers and paid runs still require your approval.

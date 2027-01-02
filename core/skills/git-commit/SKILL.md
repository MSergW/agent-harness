---
name: git-commit
description: Atomic task-owned Git staging and Conventional Commits without AI attribution trailers. Use before editing on a mainline and for commits on a task branch.
---

# Git Commit

## 1. Check authority

Check the current branch, worktree ownership, project rules and repository default (remote HEAD or repository settings). Exclude main, master, stage, develop and every default, shared, release or protected branch regardless of name. From detached HEAD or any branch you cannot verify as your own task branch, create one before editing. Use `git switch -c task/<slug>` when safe or `git worktree add -b task/<slug> <new-directory> HEAD` for isolation. Preserve existing edits. No direct mainline commits.

When the owner requests implementation, commit and push checked task work without asking. Intermediate commits need passing targeted checks. Agreed plan steps also need independent `ah-reviewer` OK before commit. Review substantive changes before delivery. Confirm that [verification evidence](../verify/SKILL.md#reuse-current-evidence) applies to the change being committed. Honor stricter project rules and owner limits. A commit-only request authorizes no push.

Capture the full task tip ID before verification. Before pushing, confirm task ownership locally and remotely, one intended destination, no mirroring or ref remapping, and only checked task commits since the remote tip (intended base for new branches). Stop and ask if uncertain.

Before each planned push verify approved scope and applicable checks and review for every commit and file in `<intended-base>..<checked-sha>`, including tests, docs, fixes and bookkeeping. Stop for unrelated work. Preserve it and ask about exclusion (keep a separate local ref) or expansion. **After scope approval renew independent review and rerun the full check before pushing expanded work.**

Defer every planned push updating an open PR until closure and notice. Immediately before publication recheck local, remote and base tips, ownership, destination and PR status. Stop on drift or uncertainty. Push only the checked commit. Substitute the full verified ID for `<checked-sha>` and the verified same-name branch for `task/retry` in `git push --no-follow-tags origin <checked-sha>:refs/heads/task/retry`. Never use a bare push, force, wildcards, extra refs or tags.

After [plan closure](../plan/SKILL.md#close-the-plan), verify review coverage and current checks.

- **New PR** — Verify the full diff, announce, then open the authorized PR without asking. Use `"<AH_ROOT>/bin/ah" pr open --plan PLAN --title TEXT --body-file FILE --reviewed BASE HEAD --check PASS`. For `PASS_WITH_GAPS` add one `--gap TEXT` per gap and for a target other than `main` add `--base BRANCH`. It pushes the checked commit, compares both remote tips, opens the PR and finishes an existing run report. Never join a separate push and PR creation in one shell command. If it stops, resolve the cause before repeating it.
- **Existing PR** — Verify local head, base and full diff, announce, then push.

Announce head, files (count and path summary for large changes), review result, latest check and verification gaps. Correct omissions first. Proceed without waiting. Confirm matching PR head and base. Reconcile mismatches before further publication or completion.

Other commits, pushes and PRs need explicit permission. Get explicit owner approval for each PR approval, auto-merge, merge, shared branch update, tag, release or deployment.

Before running an approved merge, check [branch cleanup](#5-retire-a-merged-task-branch). Check eligibility before passing `--delete-branch` on the first GitHub merge command.

## 2. Isolate task-owned files

1. Run `git status --short`, `git diff --cached --stat`, and `git log --oneline -5`.
2. Pre-existing dirty or untracked files belong to the owner — leave them untouched. If a single file mixes your edits with the owner's pre-existing edits, stop and ask before staging it.
3. Stage **explicit file paths** only (`git add path/to/file1 path/to/file2`), including both old and new paths on renames. Never run `git add .`, `git add -A`, or `git commit -a`.
4. Inspect `git diff --cached` to confirm no debug leftovers (`[DEBUG-`, scratch files, secrets) or unrelated hunks are staged.

## 3. Conventional Commit message

```text
type(scope): concise imperative subject in project language, no trailing period
```

- **Types:** `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `style` (plus any local conventions in `.harness/skills/git-commit.md` or recent `git log`).
- **Grouping:** keep code + tests + updated docs for one logical change together; commit `PROGRESS.md` / plan bookkeeping separately if requested.
- **Body:** add a short body only when the *why*, migration note, or verification constraint is non-obvious.
- **No AI attribution:** never add `Co-Authored-By` trailers or «Generated with ...» signatures.

## 4. Verify & report

Run `git commit -m "..."` (never `--no-verify` unless the owner explicitly requested it), check `git status --short`, and report the commit short SHA, subject, and any intentionally unstaged files.

## 5. Retire a merged task branch

When the owner or project requests cleanup, include it in the approved merge. This grants no separate permission to merge or push.

1. **Before merging**, verify the PR number, target, source repository, remote, task branch and full reviewed head SHA. Check `git status` and `git worktree list`. Match both published and local tips, where present, to that SHA. Only retire this task’s own unchanged branch. Preserve dirty or unrelated worktrees, shared, default, protected and release branches, and all tags.
2. **On GitHub**, include `--delete-branch` in the command that actually merges the eligible same-repository PR. For example, with an approved merge commit, use `gh pr merge <number> --merge --match-head-commit <sha> --delete-branch`. Respect the selected merge method. The head check guards the merge. It cannot guard a later deletion. Repeating `gh pr merge --delete-branch` on an already merged PR can leave the remote branch intact.
3. **Confirm the merge** on the intended target. A queued or pending merge is unfinished. Refresh the target from its remote and check `git merge-base --is-ancestor <sha> <target>` against the refreshed remote-tracking ref. For local-only work check the local target. If ancestry is unclear after a squash or rebase, still check the remote, preserve any remaining refs and report why.
4. **Verify GitHub directly** for every published task branch, including an already merged PR. Run `git ls-remote --exit-code --refs <remote> refs/heads/<branch>` against the verified source repository. Exit 2 means the branch is absent. Exit 0 means inspect the exact ref and SHA. Any other exit means verification failed. A local deletion, stale tracking ref or successful merge command cannot prove remote deletion.
5. **If the branch remains**, stop on a changed tip or uncertain ownership. For the same verified merged tip, when cleanup is authorized and project rules permit, use `git push --no-follow-tags --force-with-lease=refs/heads/<branch>:<sha> <remote> :refs/heads/<branch>` with the original reviewed SHA. Repeat the remote check after the attempt. Never override a refusal or retry with a newer SHA. If the branch remains or the check fails, report cleanup as incomplete.
6. **Check local state separately.** Switch a clean task checkout to the target if needed. If the matching merged local branch remains, use `git branch -d <branch>`. Recheck local refs and report the merge, local cleanup and remote verification separately.

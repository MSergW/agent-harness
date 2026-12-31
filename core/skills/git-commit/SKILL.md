---
name: git-commit
description: Atomic task-owned Git staging and Conventional Commits without AI attribution trailers. Use before editing on a mainline and for commits on a task branch.
---

# Git Commit

## 1. Check authority

Check the current branch, worktree ownership, project rules and repository default (remote HEAD or repository settings). Exclude main, master, stage, develop and every default, shared, release or protected branch regardless of name. From detached HEAD or any branch you cannot verify as your own task branch, create one before editing. Use `git switch -c task/<slug>` when safe or `git worktree add -b task/<slug> <new-directory> HEAD` for isolation. Preserve existing edits. No direct mainline commits.

When the owner requests implementation, commit and push checked task work without asking. Intermediate commits need passing targeted checks. Agreed plan steps also need independent `ah-reviewer` OK before commit. Review substantive changes before delivery. Confirm that [verification evidence](../verify/SKILL.md#reuse-current-evidence) applies to the change being committed. Honor stricter project rules and owner limits. A commit-only request authorizes no push.

Before pushing, verify the current branch and any existing remote counterpart belong to this task. Confirm a single intended push destination, no mirror or ref remapping, and only checked task commits in the outgoing range against the remote tip (intended base for a new branch). If uncertain, stop and ask. Push one literal same-name branch, e.g. `git push --no-follow-tags origin refs/heads/task/retry:refs/heads/task/retry`. Never use a bare push, force, wildcards, extra refs or tags.

Once the entire plan meets [closure requirements](../plan/SKILL.md#close-the-plan), verify the PR base, published head and that the closure evidence applies to that change. Open a PR without asking unless one already exists for that work. Other commits, pushes and PRs need explicit permission. Get explicit owner approval for each PR approval, auto-merge, merge, shared branch update, tag, release or deployment.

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

When the owner or project requests cleanup, make it part of finishing the approved merge. Limit cleanup to the branch used for this task.

1. Record the branch name and exact reviewed tip. Confirm the merge target and remote. Exclude default, protected, shared and release branches. Keep all tags.
2. Refresh the target from its remote. Verify the recorded tip is an ancestor of the published target with `git merge-base --is-ancestor <tip> <target>`. For local-only work check the local target. If ancestry is unclear after a squash or rebase, keep the branch and report why.
3. Check `git status` and `git worktree list`. Switch the clean task checkout to the target. Preserve unrelated worktrees, changed tips and unmerged work.
4. If the task branch was published, verify the remote tip matches the recorded tip and use a deletion lease that requires that exact SHA. Stop if it changed. For the matching local branch use `git branch -d <branch>`. Never force-delete a branch after a refusal.
5. Check the refs again and report what was deleted or retained. This procedure grants no separate permission to merge or push changes.

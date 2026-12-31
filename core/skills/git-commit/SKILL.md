---
name: git-commit
description: Atomic task-owned Git staging and Conventional Commits without AI attribution trailers. Use before editing on a mainline and for commits on a task branch.
---

# Git Commit

## 1. Check authority

Check the current branch, project rules, default branch (local remote HEAD or repository settings) and worktree ownership. Before editing on main, master, stage, develop, release or protected branches, the default branch or detached HEAD, use a dedicated task branch. Use `git switch -c <task>` when safe or `git worktree add -b <task> <new-directory> HEAD` for isolation. Preserve existing edits. If ownership or default status is unclear, use a new branch. No direct mainline commits.

On your task branch, optional intermediate commits need passing targeted checks. Review substantive changes before delivery. For an agreed plan step get independent `ah-reviewer` OK on the step before committing it. Respect stricter project approval rules. Commit authority never implies push, PR, merge or deployment.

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

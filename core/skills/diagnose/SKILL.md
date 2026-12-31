---
name: diagnose
description: Evidence-first debugging loop for bugs, regressions, flakiness, or slowdowns of unknown cause — deterministic red command first, minimal repro, falsifiable hypotheses, single-variable probes, and regression test before the fix.
---

# Diagnose

Goal: find the root cause from runnable evidence, never by guessing from code reading alone.
Never print or log raw secrets during debugging — redact them as `<REDACTED>`. Filter long logs with `rg -n -i "error|fail|fatal|panic|exception|traceback|timeout"` around the **first** real failure, not downstream cascades.

## 0. If the symptom is «back again»

Before debugging from scratch, check `git log --grep`, `PROGRESS.md`, and `docs/plans/` for the earlier fix and classify with evidence:
- **not applied** (fix never deployed / running stale process or config),
- **regression** (worked, then broke after a specific later commit),
- **incomplete fix** (covered one path/input, missed another),
- **another cause** (different error signature/trigger), or
- **missing evidence** (ask the owner for the runtime log/state).

## 1. Build a fast loop that goes RED

Before forming theories, build **one repeatable command** that reproduces the exact reported symptom in seconds (a targeted test at the real seam, CLI invocation on a fixture, curl against local preview, or replay of recorded input).
- Run it and confirm it fails for the **exact symptom** reported.
- If you cannot make it go red locally, try a recorded fixture or narrower probe. State what is missing and ask only if it blocks progress.

## 2. Minimize & rank hypotheses

Strip unrelated inputs/steps while keeping the loop red. Then rank plausible, falsifiable hypotheses, each stating a concrete prediction: *«If X is the cause, probe Y will show Z»*. Share the short list if working interactively and test from #1 down.

## 3. Single-variable probes

Test one prediction at a time (REPL/one-liner, narrow test, or a temporary log tagged `[DEBUG-xxxx]`). For slowdowns, measure baseline wall/query time first before changing anything.
- **Attack the premise rule:** if **2 fixes** built on the same assumption both fail, STOP before trying a 3rd patch. State the underlying assumption in one sentence and test *that assumption* — it is almost always wrong.

## 4. Regression test, fix, and cleanup

1. Once the root cause is proven, `rg` for sibling callers or copies of the same broken logic within scope.
2. Write the **regression test first** at the real seam, watch it fail, apply the minimal fix, and watch both the regression test and the original un-minimized Step 1 command go green.
3. Delete all `[DEBUG-xxxx]` tags and scratch files, then follow `verify` for checks and review scope.

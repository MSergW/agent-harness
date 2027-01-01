# Shared Code Review Protocol

For a module audit apply the bug classes to the assigned module regardless of diff. Report existing issues within scope as audit findings. For a diff review inspect **only** the changed lines/files assigned for the task and what they directly break in callers or tests.
Combine this protocol with the project's `REVIEW.md` and `AGENTS.md` when present. Ignore formatting, import order, and naming taste owned by linters.

## 1. Bug classes to check in changed code

- **Hard rules & security:** secrets in logs/errors/argv/responses; raw `str(e)` / `err.Error()` leaked to clients; unescaped `innerHTML` / `dangerouslySetInnerHTML` / `v-html`; unparameterized SQL/shell/template inputs; `${{ }}` interpolated directly inside GitHub Actions `run:`; new endpoints or state-changing actions missing a server-side `no right -> refused` check and test; newly added lint/security suppressions or weakened tests.
- **Reuse check:** for new behavior, search beyond the diff (`rg`) for existing helpers with compatible inputs, outputs, and edge cases before accepting a duplicate implementation.
- **Transactions & concurrency:** multi-step writes lacking atomicity; read-then-write races; locks held across network/disk I/O; migrations failing on legacy rows.
- **Resource & wait bounds:** goroutines, threads, timers, files, DB cursors, or HTTP bodies without cleanup/close; missing timeouts or unpropagated cancellation on external calls.
- **Swallowed errors & partial failure:** errors logged and dropped where callers need them; partial failure reported as full success; empty results masking a broken pipeline.
- **Multi-state operations & rollback:** walk midway failure, retry, cancel, duplicate delivery, and out-of-order events. Verify error/cleanup paths undo *every* prior side effect, not just the last one. Rejected/unparseable items must not silently count as «absent» where absence triggers deletion or revocation.
- **Marks & lifecycles:** for any flag, lock, hold, or expiry, check every writer and every clearer (manual override vs automation, failure after setting the mark, late completion of run 1 clearing run 2's mark).
- **Same rule on every path:** verify that a permission check, threshold, audit actor, or state re-read on the main write path also holds on retries, batch paths, scheduled jobs, and confirmation endpoints.
- **One value, every reader:** when adding a default or «empty/none» sentinel (`""`, `"-"`, `null`, `0`), check every reader (backend, frontend, exports, validators, migrations) so all interpret it identically.
- **Test quality:** derive expected values from requirements, never by copying production logic. Reject tests that pass when the unit under test returns empty/zero or only assert that a mock was called.

For a risky change, name one property that must survive failure and the strongest evidence for it (for example, existing rows still match after retry). Weigh frequency and harm together. A rare irreversible loss still matters.

## 2. Settle a doubt by running it

Reading is not checking. Whenever a potential finding depends on what code actually computes (regexes, escaping, parsers, boundary conditions, date/clock math), test edge inputs with a quick one-liner or narrow test run.
If a probe needs scratch edits or files, run it strictly in an isolated temporary directory (`d=$(mktemp -d) && ... && rm -rf "$d"`), never mutating the working repository or hitting real external services.

For a claimed defect fix, check the reproduction conditions, expected result and comparable before/after observations. If test sensitivity is unclear, use the [focused probe in verify](skills/verify/SKILL.md#1-project-automated-check-layers-12) and report any evidence gap.

For a performance claim in the diff, check the agreed rules against comparable baseline and candidate observations, including protected outcomes from the timed trials. Look for omitted failures, missing outputs and results combined across attempts. Report evidence gaps under `Not checked`.

## 3. Pre-existing issues vs diff findings

Defects in untouched code are **not** findings on this diff:
- Verify whether the issue already existed on the base revision (`git show HEAD:<file>` or supplied base commit).
- List untouched defects under `Pre-existing` (max 5 notes, plus any severe data-loss/auth/security bugs marked `[block: report to owner]`).

## 4. Severity & rounds (`block` vs `note`)

- **`[block]`** — wrong behavior, hard rule broken, security/data/settings loss risk (including on error paths), stuck state, failure reported as success, missing test or weakened check. Every finding needs a **concrete triggering input/state -> wrong result** (no scenario = no finding). Group identical mistakes across multiple lines into one finding.
- **`[note]`** — minor improvement safe to ship (clearer test, stale comment, non-critical edge cleanup).
- **Round discipline:** only `[block]` sends work back. `[note]` opens **no** new round — the author logs notes in `docs/plans/tech-debt.md` and ships. Maximum **3 review rounds** per change; if a `[block]` remains after round 3, stop and ask the owner. When round 2+ hits the same broken rule via another path, stop patching paths one by one and simplify the design so the invariant holds everywhere.

## 5. Required verdict format

End your response with this exact structure (omit empty optional sections, but `Findings` and `Read` are always required; write `None` under `Findings` when clean):

```text
VERDICT: OK | BLOCK

Findings
1. [block|note] <short class> — <file:line>[, <file:line>]
   <who is harmed and how; concrete input/state -> wrong result, and how verified>

Pre-existing
- [block: report to owner|note] <file:line> — <issue and triggering input>

Not checked
- <what could not be verified and why>

Read
- <files/functions inspected, failure modes tested, reuse search performed, and why the change holds>
```

If a memory card directly uncovered a finding, add `CARD_HIT: <card_id>` on its own line at the very end.

# Technical debt

- The [pilot tests](../../tests/test_plan_pilot.py) compare selected prompt fields. The separate offline rehearsal also verified the task and compared the whole specialist message across providers within each method. Carry those checks into the driver before relying on it alone.

- An agy checkout read with an explicit completed state and an empty tool output would leave the read pending and stop the review. The live representation for a zero-byte neighbor is unknown. Check a sanitized event before relaxing the completion rule.

- External review protects the current `AH_ASK_DIR`. With two different history directories inside a disposable checkout, the second `--full-project` capture included the first reader's saved messages. Old custom locations cannot be inferred from the current setting. Keep histories outside the repository and [exclude prior directories](../reference.md#external-requests) before sharing a checkout.
- Antigravity on macOS. Atomic settings replacement does not migrate custom extended attributes. A forced stop before replacement may leave a temporary copy. See the [recovery notes](../reference.md#antigravity-on-macos). A future cleanup must distinguish installer-owned copies from client files.
- `ah language` reports `{}` for both missing and unreadable preferences. Compare the host and sandbox results when diagnosing a denied read.
- Plan-bound project windows use the physical directory identity to find a batch. Someone controlling the parent can replace the project during display with an identical plan at the same path. The final digest alone cannot detect this. Compare the original directory identity again at each freshness check if protection against same-user replacements becomes necessary.

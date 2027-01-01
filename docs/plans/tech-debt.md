# Technical debt

- Antigravity on macOS. Atomic settings replacement does not migrate custom extended attributes. A forced stop before replacement may leave a temporary copy. See the [recovery notes](../reference.md#antigravity-on-macos). A future cleanup must distinguish installer-owned copies from client files.
- `ah language` reports `{}` for both missing and unreadable preferences. Compare the host and sandbox results when diagnosing a denied read.
- Plan-bound project windows use the physical directory identity to find a batch. Someone controlling the parent can replace the project during display with an identical plan at the same path. The final digest alone cannot detect this. Compare the original directory identity again at each freshness check if protection against same-user replacements becomes necessary.

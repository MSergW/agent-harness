# Agent Harness

## Current state

Use the [standalone installer](README.md#install) for one shared checkout. Preview updates with `ah update --dry-run`. Existing version directories require a [one-time migration](docs/reference.md#migrate-a-versioned-installation).

Use [the language guide](docs/language.md) to check preferences with or without hooks. Browse [specialists](specialists/README.md), [memory](docs/specialist-memory.md) and [procedures](core/skills/README.md).

The shared skill, three specialist profiles and six procedures can run without project hooks. The optional CLI provides local memory search and external review tools.

## Verification

GitHub Actions runs the offline suite on Linux, macOS and Windows. New version tags [publish a release](docs/reference.md#publishing-a-release) after the full matrix passes. Run `make check` locally or `python -X utf8 -B -m unittest discover -s tests` on Windows with Node.js on PATH. Use a temporary home for installation tests. Check actual client discovery in a fresh session before relying on an installed profile.

## Next

[Windows CI performance for 2.3.2](docs/plans/ci-2.3.2.md) covers the local test runner and nine completed hosted trials. For local diagnostics run `python3 -B tools/ci_tests.py` from the repository root. Add `--jobs 2` or `--jobs 4` to opt into module-level parallelism. Parallel runs have a default 600-second deadline. Two workers gave the lowest Windows median (146 seconds). Step 4 will remove the temporary manual selector and set the default after approval. The trial branch defaults to native unittest discovery.

See [ideas](docs/plans/ideas.md), [decisions](docs/decisions.md) and the [research notes](docs/plans/done/research-k20.md). Ideas are proposals, not active assignments.

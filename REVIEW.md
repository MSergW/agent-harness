# Reviewing Agent Harness

Use [the review protocol](core/REVIEW.md). For procedural changes, compare a routine task and a boundary case. For installer changes, check the source, generated profile and actual client separately. Check that unrelated settings and existing user files survive. For external requests inspect file selection, renames, the prompt and saved conversation. Use dummy data and offline providers in tests.

# Developing Agent Harness with its own tools

A developer may have installed a different version of the skill globally. Running the local CLI keeps tests tied to the branch under review.

- [x] Add repository instructions for [Codex](../../../AGENTS.md), [Claude Code](../../../CLAUDE.md) and [Antigravity](../../../GEMINI.md). Point each client at the local entry skill.
- [x] Keep routing preferences in [the project settings](../../../.harness/features.toml). The route command reports the active worker selection and procedure fingerprint without launching a model.
- [x] Keep public [ideas](../ideas.md) and [decisions](../../decisions.md) separate from private reports. Exercise Git ignore rules and the review filter with a synthetic report and a public control file.

To repeat the last check, run the external review tests with local stand-ins.

```bash
python3 -B -m unittest discover -s tests -p test_external_review.py
```

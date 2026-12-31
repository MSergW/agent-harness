# Language preferences and discovery in 2.2.0

Base 608dbe7, clean working tree. Initial harness fingerprint 75c7e6f103aaa294.

Goal: explain the existing roles and restore independent language preferences. Leave project text conventions and external provider prompts unchanged. No writes to user configuration.

- Check partial files, environment overrides and missing hooks. In 2.1 the SessionStart hook dropped a steps-only file, and the instructions only mentioned the default path.
- Reuse the same small reader for SessionStart and a read-only CLI. An explicit request wins for its channel. Missing notes and steps follow the reply language, which defaults to the conversation.
- Show a task, expected evidence and relevant card or procedure in each guide. Keep the four memory roles distinct from three installed profiles.
- Verify identical preferences in all three hook formats and the standalone command, including an override with no reply. Check fresh client discovery and CLI examples. Roll back by relinking the previous checkout if needed.

1. [standard] Language reader, instructions, command and cross-platform tests.
2. [standard] Specialist and skill catalogues and a memory guide.
3. [standard] Language guide, README navigation, changelog, release checks and publication.

Independent diff review covers all three steps. Require passing CI on the exact commit before publishing.

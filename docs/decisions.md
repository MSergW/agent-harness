# Design decisions

## One shared installation

Each developer chooses the clients that load Agent Harness. A symlink points at the skill in a stable checkout. Generated specialist profiles contain absolute paths, so rerun installation after changing the checkout. The installer leaves project files alone. Startup context and shell checks are optional.

## Test the current checkout

A global installation can lag behind a development branch. Work on this repository uses the local entry skill, procedures and CLI. Test generated profiles in isolation before enabling them in a client.

## Public project memory

Keep proposals, accepted decisions, finished plans and reproducible experiments in Git. Publish a small synthetic example when the original evidence contains private context. Do not copy session transcripts, service addresses, personal paths or raw reports into public documents. The local reports directory is excluded from Git and normal CLI file selection.

## Explicit external sharing

External requests require permission for the chosen provider and materials. Project automation preferences do not grant sharing permission. Use local stand-ins in the test suite.

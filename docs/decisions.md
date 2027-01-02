# Design decisions

## One shared installation

Each developer chooses the clients that load Agent Harness. One detached checkout at `~/.local/share/agent-harness` serves those clients. Skill links and generated profiles use that fixed path. Project hooks are optional and ordinary updates leave project files alone.

The official release carries a standalone bootstrap archive for install, update and recovery. Default resolution uses the latest published stable release and checks the fetched tag against its recorded commit. Explicit version pins can select historical stable tags without a published release. The archive stays usable if a pinned version predates the updater.

Transactions stage the new checkout beside the fixed path, keep the old tree until verification and record recovery data in the private sibling directory `~/.local/share/.agent-harness`. Managed client files and paths are checked before changes. This preserves client link identity during updates and allows restoration after partial writes.

Legacy version directories require a separate migration. Keep the whole old tree and verified external entries until fresh sessions and project hook checks pass. Preserve each project's hook mode, timeouts and custom settings. Rehearse the migration and rollback in an isolated home.

## Antigravity permissions

On macOS, only an explicit managed install or add selecting Antigravity grants [sandbox read access](reference.md#antigravity-on-macos). A profile generator runs in a temporary home. The bootstrap applies the rules separately in the real client configuration after committing the profiles. The shared configuration stays outside the managed inventory and recovery journal so that user edits remain independent and ordinary updates preserve revocations.

## Test the current checkout

A global installation can lag behind a development branch. Work on this repository uses the local entry skill, procedures and CLI. Test generated profiles in isolation before enabling them in a client.

## Public project memory

Keep proposals, accepted decisions, finished plans and reproducible experiments in Git. Publish a small synthetic example when the original evidence contains private context. Do not copy session transcripts, service addresses, personal paths or raw reports into public documents. The local reports directory is excluded from Git and normal CLI file selection.

## Protections follow observed problems

Agent Harness exists to automate the owner's routine. Add a check, guard or test for a problem that has occurred, and name that case. Earlier versions collected so many protections against imagined failures that work on them displaced the product. [Run reports](reference.md#run-reports) show which problems are real.

## Explicit external sharing

External requests require permission for the chosen provider and materials. Project automation preferences do not grant sharing permission. Use local stand-ins in the test suite.

The default review supplies a diff or plan and explicit attachments. A selected diff can omit sensitive unchanged sections that a checkout would expose. Keep CLI checkout access opt-in, filter the environment independently and treat old replies as part of any resumed disclosure.

## Whole-plan pilot

Start with two independent single-reader commands and [rehearse offline](plans/verification-examples.md#rehearsing-a-whole-plan-review). Compare shared evidence digests and check routes, treatment and permissions separately. A difference discovered after dispatch invalidates the comparison and stops the round. Both launched attempts remain charged. Count an uncertain launch as spent. Defer paired dispatch until the pilot demonstrates a need. Keep the standard assignment unless a separate matched comparison supports a change and the owner selects it.

## Incomplete checks

Keep the command exit and individual observations alongside the [aggregate result](plans/verification-examples.md#aggregating-project-checks). A working branch cannot waive its own required audit. Use the approved project scope and disclose each permitted exclusion. When the branch changes scope or the reporter is disputed, compare independently observed execution with each required input. A complete list printed by the disputed reporter alone cannot establish coverage. The coordinator applies this rule without changing project exit codes or requiring a new configuration file.

Use the [same evidence rule](../core/skills/verify/SKILL.md#reuse-current-evidence) for resume, acceptance and PR creation. A fresh session can reuse observations for unchanged inputs. A dirty edit or a newer interrupted attempt can invalidate them even at the same commit.

Keep experimental history and evidence local. A simulation can compare planned calls but cannot establish whether a smaller group would find the same defects. Keep the existing review schedule until independent trials measure that trade-off.

## Performance comparisons

Treat the planned series of matched measurements as one [verification attempt](../core/skills/verify/SKILL.md#reuse-current-evidence). A fast result can hide lost work. Keep timing and completed work together for each run, including the first pair. A later pair cannot erase a loss. A separate retry follows the usual evidence rules.

## CI after a merge

The offline matrix checks the files in the checkout. For a two-parent merge on `main`, the same tree on the second parent and a verified manual Test attempt can satisfy that check. GitHub run and job records provide the evidence. A tag that follows a reused result checks the original attempt again. Keep [a forced full run](reference.md#continuous-integration) available for environment changes. Revisit tree reuse before adding tests that depend on the commit, branch, history or event.

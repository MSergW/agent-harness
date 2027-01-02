# Specialist memory

A card describes a recurring failure, when to look for it and when to rule it out. Each [memory role](../specialists/) has its own method and cards. Use the role name, such as `plan-critic`, in commands. Calling `ah cards` prints a brief. You can read it locally without launching a specialist or contacting a provider.

## Try a review question

Can two requests reserve the last seat? From the harness checkout, search for likely checks, read one in full, then see what a critic would receive. In PowerShell replace `./bin/ah` with `& ./bin/ah.ps1`.

```bash
./bin/ah memory search plan-critic "last slot" --tags quotas --limit 3
./bin/ah memory show plan-critic bitter_lessons/check-then-act-last-slot
./bin/ah cards plan-critic "last slot" --tags quotas --compact --limit 1 --no-log
```

The [last-slot card](../specialists/plan-critic/memory/bitter_lessons/check-then-act-last-slot.md) asks whether both requests can pass the check before either writes. Trace the check and claim in code. If a single atomic operation covers both, the card's exclusion applies.

The compact summary currently reads `loaded=3/34 mandatory=2 matched=4`. Four optional cards matched. The limit admits one alongside two mandatory cards. Use `--cards bitter_lessons/check-then-act-last-slot` to include that card explicitly.

## Control what gets loaded

- **Search** uses an in-memory SQLite FTS5 index. Try short English terms. A match on any term or requested tag can qualify. Tags add to the text score and card weight scales the result. For tag-only selection omit the query.
- **Bundle** (`ah cards` or `ah memory bundle`) starts with the role method, all active `feedback` cards and every other active card marked `critical`. Explicit cards come next in priority. The default limit is eight ranked matches. Use `--limit 0` for every match.
- **Catalog** entries summarize remaining active cards. The normal bundle trims the catalog to fit the 18 KiB base budget. Compact mode skips it unless a targeted search finds no matches and no optional card was selected. The memory portion has a 32 KiB total limit. Reduce the limit or narrow the query if it overflows. The reviewer protocol and closing hit reminder sit outside this budget.
- **Full loads** include every active card for the role. Local `--all-cards` still checks the budget. External `review` and default `plan-review` build full role memory without that cap. [`plan-review --no-cards`](reference.md#external-requests) omits the bundle and its load record.

For acceptance, the reviewer uses the acceptance checks and leaves out the diff review protocol. For browser verification, load checks for the chosen UI mode.

```bash
./bin/ah cards reviewer --tags acceptance --limit 0 --compact --no-review-protocol --no-log
./bin/ah cards ui-reviewer --tags ui-verify --limit 0 --compact --no-log
```

## Count useful findings

By default, bundles with loaded cards and targeted searches through `ah cards` attempt to append a load record to `~/.agent-harness/memory-loads.jsonl`. It includes UTC time, role, mode, card IDs and a digest of the memory text. Use `--no-log` for a trial bundle. Standalone `memory search`, `show` and `index` leave the journals untouched. Set `HARNESS_MEMORY_DIR` to redirect both journals.

A reviewer reports `CARD_HIT: bitter_lessons/check-then-act-last-slot` only if that check directly revealed a concrete defect. The coordinator confirms the finding and records it once. **The following command writes a hit** to `memory-hits.jsonl`. Use a short sanitized note.

```bash
./bin/ah hit plan-critic bitter_lessons/check-then-act-last-slot --note "Two reservations claimed the last seat"
```

Neither loading a card nor printing the marker records a hit. Review the local evidence with these read-only commands.

```bash
./bin/ah memory index plan-critic
./bin/ah memory audit
./bin/ah memory audit plan-critic --json
```

The audit checks budgets and possible duplicates. It uses targeted loads to identify optional cards that went unseen or were selected without hits. A full load gives no evidence of selective use. Three recorded hits flag an optional card for possible promotion. **All editorial changes are manual.** Logs never change a card's text, weight, status or ranking.

## Maintain a reusable check

1. Search for an existing check, including retired cards with `memory search ROLE "terms" --scope all`. Keep project details in a [project checklist](../specialists/README.md#add-a-project-checklist).
2. Under `specialists/ROLE/memory/`, choose `lessons/` for a normal check, `bitter_lessons/` for a high-weight lesson or `feedback/` for mandatory guidance. These default to normal, high and critical respectively. An explicit weight overrides the default. Feedback stays mandatory.
3. Copy the structure of the last-slot card. Use a lowercase filename such as `reserve-before-write.md`. Match the role, give searchable tags, a trigger and an exclusion, then leave a blank line before the concrete probe. Keep the entire file within 2,048 UTF-8 bytes.
4. Repeat the search, render a trial bundle with `--no-log` and inspect the audit. The [memory reader](../core/scripts/memory.py) reads the files on each invocation. Move retired checks into `archive/` to exclude them from active bundles.

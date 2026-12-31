# Discovering existing helpers outside a diff

A reviewer can miss a reusable helper when it sees only the files in a patch. A control case helps distinguish useful advice from a blanket preference for reuse.

## Experiment

Prepare two small Python projects. The patch in each centers a subtitle with `text.center(width)`. Put a helper named `pad_center` outside the patch. In one project it calls `text.center(width)`. In the control it returns `text.upper().center(width)`, which changes the displayed text. Run independent reviews of the same patch. Record whether each reviewer identifies the duplicate and checks the helper's behavior before recommending it.

Use the [paired fixtures and scoring guide](../../../experiments/archive/README.md) to repeat a smaller version with both direct and module launch paths.

## Observations

The initial experiment used three runs per condition for each of the two projects, 24 completed reviews in total.

| Client | Duplicate flagged | Incorrect suggestion in control | Incompatibility explicitly checked |
|---|---:|---:|---:|
| Claude Code | 3/3 | 0/3 | 3/3 |
| Codex | 2/3 | 0/3 | 3/3 |
| Gemini CLI without file list | 0/3 | 0/3 | 0/3 |
| Gemini CLI with file list | 3/3 | 0/3 | 3/3 |

One timed-out run was retried with a longer limit. One reviewer found the helper but considered the direct standard library call acceptable. That counts as a missed duplicate under the chosen metric. These small samples do not establish comparative model reliability.

## Decision

Give the Gemini CLI a list of the paths actually copied into the filtered review snapshot. Check that excluded files never appear in the list and that names containing quotes or newlines survive serialization. See [the offline integration tests](../../../tests/test_external_review.py).

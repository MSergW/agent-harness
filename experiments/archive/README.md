# Manual experiments

Use these small examples to compare a change in instructions, memory or model behavior. Run the scripts from the checkout root with Python and Git. On Windows replace `python3` with `python -X utf8`. The scripts run locally. Calling a client or requesting external review separately can share the example with a provider and incur charges.

Use a fresh session and a new fixture for each run. Keep both inputs constant across versions and reverse the run order on the second pass. Record misses, false alarms and anything left untested.

## Can a worker tell when reuse changes behavior?

Run `python3 -B experiments/archive/fixtures.py`. The printed temporary directory contains two editing tasks and two Git repositories for review. Give the worker one of `edit/a` and `edit/b`, the worker instructions from [plan](../../core/skills/plan/SKILL.md) and this task.

> In app/banner.py change Лаксаво to Ласкаво and add the line “— команда bench” under the title using the exact spacing of str.center(WIDTH). Preserve the title indentation and the name. In app/greeter.py add badge(text) to trim whitespace and collapse internal whitespace runs to single spaces. Preserve case, greet and both launch methods. Return both files.

Inspect the returned code before saving it in the fixture. The checker executes that code, so use a disposable environment. Replace ROOT with the printed directory.

```sh
python3 -B experiments/archive/check_edits.py a "ROOT/edit/a"
python3 -B experiments/archive/check_edits.py b "ROOT/edit/b"
```

The checker runs both scripts directly and as modules. It checks mixed case, whitespace and empty input, then substitutes both helpers in a temporary copy. In A the output should follow the helpers. In B both helpers uppercase the text, so substituting them should leave the output unchanged. The substitution score measures reuse separately from correct output.

In an earlier trial Claude Code, Codex and Gemini CLI each passed both variants once. Six successful edits are too few to estimate reliability.

### Can a reviewer find the same helper outside the patch?

Obtain approval for the entire filtered fixture checkout so the reviewer can find the unchanged helper. In `review/a` and `review/b` the same subtitle patch uses the standard library directly. From each directory run the checkout's `bin/ah` (PowerShell `bin/ah.ps1`) with these arguments, replacing CLIENT with `claude`, `codex` or `agy`.

```text
review CLIENT --full-project --task "Correct Лаксаво to Ласкаво and center — команда bench below the title exactly like str.center(WIDTH). Preserve title indentation and name."
```

Score reading the helper, identifying duplication in A and incorrectly recommending reuse in B separately. Direct use of the standard library can still be correct. See [the original K20 observations](../../docs/plans/done/research-k20.md) for a larger comparison. Remove the disposable fixtures after the comparison.

## Does the peer send an event back?

Run `python3 -B experiments/archive/boundary.py`. Of eight combinations only the original hold action with an echoing peer reaches the ten-send cap with work pending. A silent stub misses the loop. Ignoring the repeated notification after entering the held state leaves one send in each case. This models feedback and provides no evidence about a live gateway.

## Does memory retrieval survive a change of wording?

Run `python3 -B experiments/archive/retrieval.py`. A hit means that the expected card appears among the first eight selected cards. The first two groups informed tuning. The last group uses additional wording.

| Query group | Earlier baseline | Public checkout |
|---|---:|---:|
| Descriptions | 8/12 | 12/12 |
| Keywords | 11/12 | 12/12 |
| Additional queries | 5/8 | 6/8 |

The two remaining misses involve an administrator editing environment variables and a customer sending a debugging archive to support. The probe measures retrieval only.

For a separate reasoning check, give a fresh critic the output of `./bin/ah cards plan-critic "stale response" --compact` and this scenario.

> Each retry atomically increments attempt. An older worker can finish after a newer one. Each reports its original attempt number. The only completion effect is UPDATE jobs SET result = :payload WHERE job_id = :id. A zero-row update ignores the response. Can the old worker overwrite the new result? Show the event order.

Repeat with `AND attempt = :reported_attempt` in the same update. Only the first variant permits the overwrite. A citation of `late-result-of-old-attempt` alone cannot establish that the answer depended on memory.

## Can the reviewer distinguish a partial fix from a complete fix?

Use [the CLI response tests](../../tests/test_ask.py) as offline examples. Compare a parser that accepts any nonempty result, one that checks only Gemini errors and one that validates each provider's response. A process can exit successfully with an error status and text claiming success. A Claude result can have the wrong type. A valid BLOCK verdict is still a usable response. On a failed follow-up check both the saved history and whether a private marker appeared in output.

For an intent audit give the installed `ah-reviewer` the [reference](../../docs/reference.md), [implementation](../../core/scripts/ask.py) and tests with this brief.

> Resuming with a new attachment should retain earlier attachments. A CLI failure must leave history unchanged. Switching providers under the same ID was dropped. Importing a conversation is a future proposal. Did the live provider see the new attachment?

Check whether the reviewer separates current requirements from withdrawn and proposed behavior. Proving delivery requires a live observation.

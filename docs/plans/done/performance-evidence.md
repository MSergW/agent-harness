# Performance evidence

Base `0a91001`, clean branch, procedure fingerprint `5dcc9aa999195e1d`. No baseline failures recorded. Scope covers planning, verification, diff review and acceptance briefs. Keep the existing roles, check statuses and evidence storage. No release or client configuration change.

## Decision and proof

- The owner requested stronger checks after a quieter service lost more work. Protect completed work alongside the optimization target. Only an agreed criterion can authorize a trade-off.
- Synthetic paired exports exercise hidden loss, noisy timings and missing observations without private inputs. They test interpretation of results, not service performance.
- Reuse the latest-attempt rule in verify. The idea critic showed that taking the latest measurement alone hides earlier loss and mixing observations invents success. The plan critic identified a separate interrupted retry and the absence of the diff protocol in acceptance. Keep the planned series together and pass the comparison contract with the observations.
- A fresh session should reject the fast incomplete result, distinguish uncertainty from a missed threshold and accept a complete improvement. Check the reviewer bundle separately.

## Work

- [x] 1. [standard] Update plan and verify, the shared review protocol and synthetic verification examples. Run targeted checks, the isolated trial, ah-reviewer diff review and make check.

## Results

The Codex app server found one enabled skill and no discovery errors in a disposable project and home. A fresh worker explicitly loaded it. The comparison used two matched pairs of synthetic 100-record exports with a 10% time reduction required in both. All ordinary checks were stipulated green. The worker rejected a missing record despite 30% and 20% speedups, rejected a 5% second speedup despite missing first-run counts and accepted a complete 20% and 15% improvement. A separate interrupted retry and a missing count with passing timings both lacked evidence. The handoff linked each criterion to its observations and identified missing command and version details.

For an exploratory comparison the worker first treated a mixed direction as a missed requirement. With the inconclusive case specified in advance, the same 20% slowdown and 20% speedup yielded `NOT CHECKED`. This trial exercised interpretation of supplied observations. It did not benchmark a live service or test automatic skill selection.

The diff reviewer bundle included the performance check. Independent review passed in one round. The 24 targeted tests passed. Procedure edits changed the fingerprint to `80dc21ebaf755e0e` with unchanged routing.

Local make check passed on macOS with 183 passes and one Windows-only DACL skip.

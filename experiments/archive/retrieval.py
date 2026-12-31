"""Manual top-eight recall probe. No sessions, journal writes or network."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core/scripts"))
import memory

CASES = [
    ('reviewer', 'export-reuses-paged-query', 'download all filtered rows from grid', 'export pagination'),
    ('reviewer', 'cleared-number-becomes-zero', 'empty input in price editor', 'number validation'),
    ('reviewer', 'rights-checked-only-at-start', 'operator loses access while waiting for approval', 'permissions revocation'),
    ('reviewer', 'external-status-has-more-values', 'provider returns error and result together', 'external status'),
    ('plan-critic', 'late-result-of-old-attempt', 'another request completes before the first', 'stale response'),
    ('plan-critic', 'manual-step-to-remember', 'upgrade requires engineer changing settings', 'manual step'),
    ('plan-critic', 'quota-counts-only-finished-work', 'two customers submit jobs at once', 'quota concurrency'),
    ('plan-critic', 'duplicated-state-with-sync', 'copy the same value to another table', 'state sync'),
    ('security-reviewer', 'history-restore-as-write-path', 'undo old document version permissions', 'restore history'),
    ('security-reviewer', 'sanitized-copy-keeps-data', 'share diagnostics bundle outside project', 'sanitized copy'),
    ('ui-reviewer', 'background-refresh-interrupts', 'polling resets form during typing', 'background refresh'),
    ('ui-reviewer', 'middle-widths-break-first', 'tablet landscape toolbar alignment', 'responsive layout')]
EXTRA = [
    ('reviewer', 'external-status-has-more-values', 'CLI finished with warnings'),
    ('reviewer', 'external-status-has-more-values', 'remote API returns payload even on failure'),
    ('plan-critic', 'late-result-of-old-attempt', 'retry old worker overwrites latest job result'),
    ('plan-critic', 'late-result-of-old-attempt', 'out of order network replies'),
    ('plan-critic', 'manual-step-to-remember', 'configuration drift after deploying updates'),
    ('plan-critic', 'manual-step-to-remember', 'administrator must edit environment variables'),
    ('security-reviewer', 'sanitized-copy-keeps-data', 'development database has production data'),
    ('security-reviewer', 'sanitized-copy-keeps-data', 'customer sends debugging archive to support'),
]


def measure(label, cases):
    hits = 0
    for role, expected, query in cases:
        bundle = memory.select_cards(memory.SPECIALISTS, role, query=query, compact=True)
        ids = [card["stem"] for card in bundle["selected"]]
        if expected in ids:
            hits += 1
        else:
            print("miss", role, expected, query)
    print(label, hits, "/", len(cases))


if __name__ == "__main__":
    measure("description", [(r, s, q) for r, s, q, _ in CASES])
    measure("keywords", [(r, s, k) for r, s, _, k in CASES])
    measure("additional", EXTRA)

"""Measure the full offline unittest suite from the repository root."""
import argparse
from collections import Counter
import os
import re
import sys
import time
import unittest


def cases(suite):
    """Snapshot IDs before unittest consumes the suite, preserving its fixture order."""
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


class TimedResult(unittest.TextTestResult):
    """Time parent tests from before setUp through the end of cleanups."""

    def startTestRun(self):
        super().startTestRun()
        self.rows = []

    def startTest(self, test):
        super().startTest(test)
        self.success = False
        self.before = self.counts()
        self.started = time.perf_counter()

    def addSuccess(self, test):
        super().addSuccess(test)
        self.success = True

    def counts(self):
        # A subtest or cleanup may add several events for a single parent.
        return {"error": len(self.errors), "failure": len(self.failures),
                "unexpected_success": len(self.unexpectedSuccesses),
                "expected_failure": len(self.expectedFailures), "skip": len(self.skipped)}

    def stopTest(self, test):
        elapsed = time.perf_counter() - self.started
        outcome = next((name for name, count in self.counts().items() if count > self.before[name]),
                       "ok" if self.success else "incomplete")
        self.rows.append((test.id(), type(test).__module__, outcome, elapsed))
        super().stopTest(test)


def run_suite(suite):
    """Keep the original verbose unittest diagnostics separate from the timing data."""
    started = time.perf_counter()
    result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(suite)
    elapsed = time.perf_counter() - started
    return dict(rows=result.rows, success=result.wasSuccessful(), count=result.testsRun,
                overhead=max(0.0, elapsed - sum(row[3] for row in result.rows)))


def complete(expected, report):
    ids = [row[0] for row in report["rows"]]
    return (bool(expected) and report["count"] == len(ids) == len(expected) == len(set(expected))
            and set(ids) == set(expected)
            and all(row[2] != "incomplete" for row in report["rows"]))


def identifier(value):
    return value if re.fullmatch(r"[a-zA-Z0-9_.]{1,200}", value) else "redacted"


def summary(report, elapsed, discovery, passed):
    rows = report["rows"]
    modules = Counter()
    for _, module, _, duration in rows:
        modules[module] += duration
    counts = Counter(row[2] for row in rows)
    process = (f" | Cumulative process and import overhead {report['process']:.3f}s"
               if "process" in report else "")
    lines = ["### Offline suite", "", f"Suite passed {int(passed)} / 1", "",
             f"Elapsed {elapsed:.3f}s | Discovery {discovery:.3f}s | "
             f"Cumulative fixture and runner overhead {report['overhead']:.3f}s{process}",
             "", f"Tests {report['count']} | " + " | ".join(
                 f"{name} {counts[name]}" for name in sorted(counts)),
             "", "#### Slowest tests", ""]
    for name, _, _, duration in sorted(rows, key=lambda row: -row[3])[:10]:
        lines.append(f"- {duration:.3f}s `{identifier(name)}`")
    lines.extend(["", "#### Module test totals", ""])
    for module, duration in modules.most_common():
        lines.append(f"- {duration:.3f}s `{identifier(module)}`")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", choices=(1, 2, 4), type=int, default=1)
    parser.add_argument("--timeout", type=int, help="parallel suite deadline in seconds (1-600)")
    args = parser.parse_args()
    if args.timeout is not None and (args.jobs == 1 or not 1 <= args.timeout <= 600):
        parser.error("--timeout requires parallel jobs and a value between 1 and 600")
    started = time.perf_counter()
    if args.jobs == 1:
        # Match python -m unittest: tests import both siblings and tools.* from the root.
        sys.path.insert(0, os.getcwd())
        suite = unittest.TestLoader().discover("tests")
        expected = [test.id() for test in cases(suite)]
        discovery = time.perf_counter() - started
        report = run_suite(suite)
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from ci_pool import parallel
        expected, report, discovery = parallel(args.jobs, args.timeout or 600, complete)
    accounted = complete(expected, report)
    passed = accounted and report["success"]
    text = summary(report, time.perf_counter() - started, discovery, passed)
    for name, _, outcome, duration in report["rows"]:
        print(f"{duration:.3f}s {outcome} {identifier(name)}", file=sys.stderr)
    print(text, end="")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
            stream.write(text)
    if not accounted:
        print("Incomplete, duplicate, unexpected or empty test results.", file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

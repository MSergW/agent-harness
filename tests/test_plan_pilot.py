"""Offline rehearsal only. No provider executable, model, scoring key or saved replies."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cli_support import test_env

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
import ask
import external_review
from executables import git_command


ROUTES = {"claude": "opus", "agy": "gemini-4-neon-high"}
VARIANTS = ("in original order with all fields", "alphabetically with only IDs")
# One single-reader invocation per cell. CLI output caps are uncontrolled.
SCHEDULE = (("claude", False), ("agy", True), ("claude", True), ("agy", False))
BRIEF = """Read the entire plan against the owner's goal, recorded decisions and the repository files it touches or should touch.
1. Challenge unnecessary scope, state or ceremony not justified by observed failures.
2. Trace scenarios, state transitions, interruptions and scoring or acceptance tables end-to-end: show how the plan could pass its own checks while violating the goal, or leave an outcome without a rule.
3. Verify exact insertion points, neighboring unedited rules, omitted docs or tests, platform limits and stated numeric budgets (recount words, turns or limits directly).
Report only substantive defects with a concrete trigger → wrong outcome, propose exact replacement text, separate true owner trade-offs from technical fixes, and list what you could not verify (or state that no material issues remain)."""


def environment(home):
    return test_env(dict(HOME=str(home), PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1",
                         GIT_CONFIG_GLOBAL=os.devnull, AH_ASK_DIR=str(home / "sessions"),
                         PRIVATE_CANARY="PRIVATE_ENVIRONMENT"))


def acknowledge(provider, prompt, files):
    """Static reader of bytes supplied in memory. Never interpret project instructions."""
    if "Approved goal: " not in prompt or "Review material (plan):" not in prompt:
        raise AssertionError("missing goal or plan")
    if provider == "claude":
        return json.dumps(dict(model="claude-opus-4-7", result="PRIVATE_ACK"))
    events = [dict(event="init", init=dict(model=ROUTES[provider]))]
    for index, (name, data) in enumerate(files.items()):
        tool = dict(name="read_file", parameters=dict(Path=name), output="ok", bytes_read=len(data))
        events.append(dict(event="step_update", step_update=dict(step_index=index, tool_info=tool)))
    events.append(dict(event="result", result=dict(status="SUCCESS", response="PRIVATE_ACK")))
    return "\n".join(map(json.dumps, events))


def capture(repo, provider, opened, checkout=True, unavailable=False):
    """Run one real plan-review assembly, intercepting only the CLI process boundary."""
    args = [provider, "plan.md", "--goal", "goal.md", "--model", ROUTES[provider],
            "--transport", "cli", "--timeout", "240", "--task", "Review the complete plan."]
    if checkout:
        args.append("--full-project")
    if opened:
        args.extend(["--brief", "-", "--no-cards"])
    calls = []
    real_run = subprocess.run
    check = unittest.TestCase()

    def offline(argv, **kwargs):
        if argv[0] == git_command():
            return real_run(argv, **kwargs)
        check.assertEqual(argv[0], provider)
        check.assertEqual(kwargs["timeout"], 240)
        check.assertEqual(argv[argv.index("--model") + 1], ROUTES[provider])
        check.assertNotIn("--effort", argv)
        folder = Path(kwargs["cwd"]).resolve()
        files = {p.relative_to(folder).as_posix(): p.read_bytes()
                 for p in folder.rglob("*") if p.is_file()}
        prompt = kwargs["input"]
        check.assertFalse("PRIVATE_" in str((argv, kwargs["env"], files, prompt)), "private input exposed")
        if provider == "agy":
            allowed = json.loads(argv[argv.index("--settings") + 1])["permissions"]["allow"]
            names = ["question.txt"] + (["project", "files.jsonl"] if checkout else [])
            check.assertCountEqual(allowed, [f"read_file({folder / name})" for name in names])
            check.assertEqual(prompt, "")
            prompt = files["question.txt"].decode()
        else:
            check.assertEqual(argv[argv.index("--tools") + 1], "Read,Grep,Glob" if checkout else "")
            messages = json.loads(prompt.split("\n", 1)[1])
            check.assertEqual([msg["role"] for msg in messages], ["user"])
            prompt = messages[0]["content"]
        calls.append((prompt, files))
        if unavailable:
            raise FileNotFoundError(provider)
        return subprocess.CompletedProcess(argv, 0, acknowledge(provider, prompt, files), "")

    output, notice = io.StringIO(), io.StringIO()
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as home, io.TextIOWrapper(io.BytesIO(BRIEF.encode())) as stdin, \
            patch.dict(os.environ, environment(Path(home)), clear=True), patch.object(sys, "stdin", stdin), \
            patch.object(ask, "windows_provider", lambda name: [name]), patch.object(subprocess, "run", offline), \
            patch.object(ask, "api", side_effect=AssertionError("unexpected API transport")), \
            redirect_stdout(output), redirect_stderr(notice):
        try:
            os.chdir(repo)
            external_review.run("plan-review", args, ask)
        except (ValueError, FileNotFoundError):
            check.assertEqual(len(calls), int(unavailable))
            check.assertFalse(list((Path(home) / "sessions").glob("*.json")))
            raise
        finally:
            os.chdir(cwd)
    check.assertEqual(len(calls), 1)
    check.assertEqual(output.getvalue().strip(), "PRIVATE_ACK")
    check.assertIn(f"requested={ROUTES[provider]} effort=n/a", notice.getvalue())
    reported = "claude-opus-4-7" if provider == "claude" else ROUTES[provider]
    check.assertIn(f"reported={reported}", notice.getvalue())
    return notice.getvalue(), *calls[0]


def manifest(notice):
    digest, = re.findall(r"^manifest=([0-9a-f]{64})$", notice, re.M)
    return digest


class PlanPilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "private.txt").write_text("PRIVATE_SCORING_CANARY")

    def project(self, variant=VARIANTS[0]):
        repo = self.root / variant
        repo.mkdir()
        sources = {"goal.md": b"Retain the original order. Keep consumers working.",
                   "plan.md": f"Export records {variant}.".encode(),
                   "consumer.py": b"def label(row): return row['label']"}
        for path, data in sources.items():
            (repo / path).write_bytes(data)
        for args in (["init", "-q"], ["add", "."],
                     ["-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture"]):
            subprocess.run([git_command(), *args], cwd=repo, env=environment(self.root),
                           capture_output=True, check=True)
        return repo, sources

    def test_matched_readings(self):
        cases = {v: self.project(v) for v in VARIANTS}
        digests = set()
        for variant, (repo, sources) in cases.items():
            matched = set()
            other, = cases.keys() - {variant}
            for provider, opened in SCHEDULE:
                with self.subTest(variant=variant, provider=provider, opened=opened):
                    notice, prompt, files = capture(repo, provider, opened)
                    matched.add(manifest(notice))
                    expected = {"project/" + name: data for name, data in sources.items()}
                    if provider == "agy":
                        self.assertEqual(files.pop("question.txt"), prompt.encode())
                        inventory = files.pop("files.jsonl").splitlines()
                        self.assertCountEqual(map(json.loads, inventory), sources)
                        self.assertIn("read_telemetry=verified_eof", notice)
                    self.assertEqual(files, expected)
                    self.assertNotIn("consumer.py", prompt)
                    self.assertNotIn(sources["consumer.py"].decode(), prompt)
                    self.assertIn(sources["goal.md"].decode(), prompt)
                    self.assertIn(sources["plan.md"].decode(), prompt)
                    self.assertNotIn(other, prompt)
                    self.assertEqual(BRIEF in prompt, opened)
                    self.assertEqual("CARD_HIT" in prompt, not opened)
                    self.assertEqual("Finding 0" in prompt, not opened)
            self.assertEqual(len(matched), 1)
            digests.update(matched)
        self.assertEqual(len(digests), 2)

    def test_declined_checkout_and_dirty_plan_invalidate_match(self):
        repo, _ = self.project()
        baseline = manifest(capture(repo, "claude", False)[0])
        notice, prompt, files = capture(repo, "agy", True, checkout=False)
        self.assertEqual(files, {"question.txt": prompt.encode()})
        self.assertNotIn("def label(row)", prompt)
        self.assertNotEqual(baseline, manifest(notice))
        (repo / "plan.md").write_bytes(b"Dirty revision.")
        notice, prompt, files = capture(repo, "agy", True)
        self.assertEqual(files["project/plan.md"], b"Dirty revision.")
        self.assertIn("Dirty revision.", prompt)
        self.assertNotEqual(baseline, manifest(notice))

    def test_unavailable_reader_and_conflicting_exclusion(self):
        repo, _ = self.project()
        capture(repo, "claude", False)
        with self.assertRaisesRegex(FileNotFoundError, "agy"):
            capture(repo, "agy", True, unavailable=True)
        (repo / ".harness").mkdir()
        (repo / ".harness/settings.json").write_text('{"review_exclude":["goal.md"]}')
        with self.assertRaisesRegex(ValueError, "excluded input"):
            capture(repo, "claude", True)

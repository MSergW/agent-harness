from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import tempfile
import unittest


from core.scripts.notice_paths import private_base

HOOK = Path(__file__).resolve().parents[1] / "core/hooks/notice.py"
COMMAND = [sys.executable, "-I", "-B", "-X", "utf8", str(HOOK)]
PROMPT = "  private instruction\r\nПример 🛠\n"
ARGS = {"subagent_type": "ah-plan-worker", "model": "sonnet",
        "description": "change-a", "prompt": PROMPT}
EVENT = {"hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": ARGS,
         "cwd": "/tmp/пример", "session_id": "session-1", "tool_use_id": "call-2",
         "transcript_path": "/unused/private"}


def encode(event):
    return json.dumps(event, ensure_ascii=False).encode("utf-8")


def invoke(raw, path):
    return subprocess.run(COMMAND + [path], input=raw, capture_output=True,
                          timeout=7, check=True)


class NoticeHookTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = os.path.join(directory.name, "peer")

    def assert_denied(self, result):
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertEqual(output["permissionDecision"], "deny")
        reason = output["permissionDecisionReason"].lower()
        self.assertIn("unknown", reason)
        self.assertIn("terminal", reason)
        self.assertIn("do not retry", reason)
        self.assertNotIn(b"private", result.stdout)

    def test_unrelated_calls_need_no_listener(self):
        for event in (dict(EVENT, tool_name="Bash", tool_input={"command": "true"}),
                      dict(EVENT, tool_input={"prompt": PROMPT}),
                      dict(EVENT, tool_input={"subagent_type": "ah-plan-critic",
                                              "description": "Review this plan", "prompt": PROMPT}),
                      dict(EVENT, tool_input=dict(ARGS, subagent_type="ah-reviewer"))):
            result = invoke(encode(event), self.path)
            self.assertEqual((result.stdout, result.stderr), (b"", b""))

    def test_missing_peer_and_indeterminate_payloads_deny_without_echo(self):
        denied = invoke(encode(EVENT), self.path)
        self.assert_denied(denied)
        for raw in (b"", b"[]", b"\xff", b"[" * 5000,
                    encode(dict(EVENT, tool_input={"private": float("nan")})),
                    encode(EVENT) + b"{}",
                    encode(EVENT).replace(b'"ah-plan-worker"', b'"ah-plan-worker","subagent_type":"other"'),
                    encode(dict(EVENT, tool_input={"subagent_type": None})),
                    encode(dict(EVENT, tool_input={"prompt": "x" * (1024 * 1024)}))):
            with self.subTest(length=len(raw)):
                result = invoke(raw, self.path)
                self.assertEqual(result.stdout, denied.stdout)
                self.assertEqual(result.stderr, b"")


@unittest.skipUnless(os.name == "posix" and hasattr(socket, "AF_UNIX"), "Unix socket hook")
class NoticePeerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        directory = self.stack.enter_context(tempfile.TemporaryDirectory(prefix="s-", dir=private_base(create=True)))
        self.path = os.path.join(directory, "notify.sock")
        self.listener = self.stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        self.listener.bind(self.path)
        os.chmod(self.path, 0o600)
        self.listener.listen()
        self.listener.settimeout(6)

    def start(self, event, close=True):
        child = self.stack.enter_context(subprocess.Popen(
            COMMAND + [self.path], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        self.stack.callback(child.kill)
        child.stdin.write(encode(event))
        child.stdin.flush()
        if close:
            child.stdin.close()
        return child

    def finish(self, child, denied):
        self.assertEqual(child.wait(timeout=6), 0)
        self.assertEqual(child.stderr.read(), b"")
        output = child.stdout.read()
        if denied:
            self.assertEqual(json.loads(output)["hookSpecificOutput"]["permissionDecision"], "deny")
        else:
            self.assertEqual(output, b"")

    def request(self, peer):
        peer.settimeout(5)
        with peer.makefile("rb") as stream:
            data = stream.read(8193)
        self.assertLessEqual(len(data), 8192)
        self.assertTrue(data.endswith(b"\n"))
        self.assertEqual(data.count(b"\n"), 1)
        request = json.loads(data)
        self.assertGreater(int(request.pop("expires")), time.clock_gettime_ns(time.CLOCK_MONOTONIC))
        self.assertEqual(request, {
            "session": "session-1", "cwd": "/tmp/пример", "call": "call-2",
            "role": "ah-plan-worker", "id": "change-a", "model": "sonnet",
            "prompt_sha256": hashlib.sha256(PROMPT.encode("utf-8")).hexdigest(),
        })

    def test_only_exact_receipt_and_eof_are_neutral(self):
        for reply in (b"RECORDED\n", b"", b"RECORDED", b"RECORDED\n!", b"REJECTED\n"):
            with self.subTest(reply=reply):
                child = self.start(dict(EVENT, tool_input=dict(ARGS, run_in_background=False)))
                with self.listener.accept()[0] as peer:
                    self.request(peer)
                    peer.sendall(reply)
                self.finish(child, denied=reply != b"RECORDED\n")

    def test_missing_eof_on_stdin_or_receipt_times_out(self):
        no_reply_eof = self.start(EVENT)
        with self.listener.accept()[0] as peer:
            self.request(peer)
            no_input_eof = self.start(EVENT, close=False)
            peer.sendall(b"RECORDED\n")
            self.finish(no_reply_eof, denied=True)
            self.finish(no_input_eof, denied=True)

    def test_unrelated_agent_does_not_contact_listener(self):
        result = invoke(encode(dict(EVENT, tool_input=dict(ARGS, subagent_type="other"))), self.path)
        self.assertEqual((result.stdout, result.stderr), (b"", b""))
        self.listener.setblocking(False)
        with self.assertRaises(BlockingIOError):
            self.listener.accept()

    def test_bad_reserved_calls_do_not_reach_peer(self):
        cases = [
            dict(EVENT, hook_event_name="PostToolUse"), dict(EVENT, tool_name="Task"),
            dict(EVENT, cwd="я" * 4096), dict(EVENT, tool_input=None),
        ]
        marked = dict(ARGS, description="ah-notice:change-a")
        cases.append(dict(EVENT, tool_input={k: v for k, v in marked.items() if k != "subagent_type"}))
        for role in ("ah-plan-worker", "ah-plan-critic", "bad role"):
            cases.append(dict(EVENT, tool_input=dict(marked, subagent_type=role)))
        for key in ("session_id", "cwd", "tool_use_id"):
            cases.append({k: v for k, v in EVENT.items() if k != key})
        for key in ("model", "description", "prompt"):
            cases.append(dict(EVENT, tool_input={k: v for k, v in ARGS.items() if k != key}))
        for patch in ({"model": "inherit"}, {"description": "private text"},
                      {"subagent_type": "ah-plan-"}, {"prompt": 5}, {"name": "override"},
                      {"run_in_background": True}, {"run_in_background": 0}):
            cases.append(dict(EVENT, tool_input=dict(ARGS, **patch)))
        self.listener.setblocking(False)
        for index, event in enumerate(cases):
            with self.subTest(case=index):
                result = invoke(encode(event), self.path)
                self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
                with self.assertRaises(BlockingIOError):
                    self.listener.accept()

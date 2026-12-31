"""Cross-process journal and session contracts for Unix and Windows."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cli_support import ah_args, directory_link, test_env as cli_env

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
import platform_io


class LocalIO(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "private history"
        self.env = cli_env(dict(os.environ, AH_ASK_DIR=str(self.folder),
                                HARNESS_MEMORY_DIR=str(self.root)))

    def test_concurrent_rotation(self):
        log = self.root / "memory-loads.jsonl"
        log.write_bytes(b" " * 1024**2)
        workers = [subprocess.Popen(ah_args("cards", "reviewer", "migration"),
                                    cwd=self.root, env=self.env, stdout=subprocess.DEVNULL)
                   for _ in range(5)]
        for worker in workers:
            self.assertEqual(worker.wait(timeout=45), 0)
        self.assertEqual((self.root / (log.name + ".1")).stat().st_size, 1024**2)
        rows = [json.loads(row) for row in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), len(workers))
        self.assertEqual({row["role"] for row in rows}, {"reviewer"})

    def test_busy_resume_fails_before_reading_session(self):
        platform_io.private_directory(self.folder)
        sid = "a" * 24
        session = self.folder / (sid + ".json")
        with platform_io.private_temp(self.folder) as tmp:
            tmp.write("invalid")
        os.replace(tmp.name, session)
        platform_io.private_file(session)

        def resume():
            result = subprocess.run(ah_args("ask", "--resume", sid, "hello"), cwd=self.root,
                                    env=self.env, capture_output=True, timeout=8)
            self.assertNotEqual(result.returncode, 0)
            return result.stderr

        with platform_io.file_lock(self.folder / (sid + ".lock")):
            busy = resume()
        self.assertNotIn(b"invalid session", busy)
        self.assertIn(b"invalid session", resume())
        self.assertEqual(session.read_bytes(), b"invalid")

    def test_history_rejects_directory_link(self):
        target = self.root / "target"
        platform_io.private_directory(target)
        directory_link(self.folder, target)
        with self.assertRaises(ValueError):
            platform_io.private_directory(self.folder)
        if os.name == "nt":
            with self.assertRaises(ValueError):
                platform_io.private_directory(self.folder / "child")
            self.assertFalse((target / "child").exists())

    @unittest.skipUnless(os.name == "nt", "Windows DACL")
    def test_untrusted_read_grant(self):
        platform_io.private_directory(self.folder)
        with platform_io.private_temp(self.folder) as tmp:
            tmp.write("fixture")
        key = Path(tmp.name)
        platform_io.private_file(key)
        for path, verify in ((key, platform_io.private_file), (self.folder, platform_io.private_directory)):
            subprocess.run(["icacls", str(path), "/grant", "*S-1-1-0:(R)"], check=True,
                           stdout=subprocess.DEVNULL)
            with self.assertRaisesRegex(ValueError, "ACL"):
                verify(path)

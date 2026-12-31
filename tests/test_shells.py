from pathlib import Path
import subprocess
import sys
import unittest

from cli_support import ah_args

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core/hooks"))
import guard


class ShellTests(unittest.TestCase):
    def test_powershell_paths(self):
        for command in (
            r"Remove-Item .\.git, .\build -Recurse", r"Remove-Item -Path:.\.git -Recurse",
            r"Get-Content .\.env, .\other.txt",
            r"Get-Content .\.env", r"gc C:\repo\.env.production",
            r"Remove-Item -Recurse -Force '.\.git'", r"del C:\dir\.Git\config",
            r'& "C:\Program Files\Git\bin\git.exe" reset --hard',
            r"pwsh -Command 'git.exe restore .\'",
        ):
            with self.subTest(command=command):
                self.assertIsNotNone(guard.check_command(command, guard.SAFE_ENV_SUFFIXES))
        for command in (r'Get-Content "D:\my repo\.env.example"', r"git.exe status", r"Remove-Item .\.github"):
            self.assertIsNone(guard.check_command(command, guard.SAFE_ENV_SUFFIXES))

    def test_dispatch(self):
        version = (ROOT / "VERSION").read_text().strip()
        self.assertEqual(subprocess.check_output(ah_args("--version"), text=True).strip(),
                         "Agent Harness " + version)
        result = subprocess.run(ah_args("no-such-command"), capture_output=True)
        self.assertEqual(result.returncode, 2)

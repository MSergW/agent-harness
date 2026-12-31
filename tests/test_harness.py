#!/usr/bin/env python3
"""End-to-end tests for Agent Harness: memory cards, FTS5 search, profile installer, and shell guard."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from cli_support import ah_args, directory_link, file_link, test_env

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "core" / "scripts"
HOOKS = ROOT / "core" / "hooks"

sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(HOOKS))
import guard
import install
import memory


class TestMemoryAndCards(unittest.TestCase):
    def test_all_140_cards_and_budgets(self):
        expected_counts = {
            "reviewer": 65,
            "plan-critic": 34,
            "security-reviewer": 18,
            "ui-reviewer": 23,
        }
        total = 0
        for role, expected in expected_counts.items():
            method, active = memory.load_role_cards(ROOT / "specialists", role)
            self.assertTrue(method.startswith("# "))
            self.assertEqual(len(active), expected, f"unexpected count for {role}")
            for q in ("", "migration auth timeout"):
                res = memory.select_cards(ROOT / "specialists", role, query=q)
                self.assertLessEqual(res["mandatory_bytes"], memory.MAX_MANDATORY_BYTES)
                self.assertLessEqual(res["total_bytes"], memory.MAX_TOTAL_MEMORY_BYTES)
                self.assertEqual(res["catalog_omitted"], 0, f"catalog truncated for {role} (query={q!r})")
            total += len(active)
        self.assertEqual(total, 140)

    def test_cli_bundle_and_hit_tracking(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HARNESS_MEMORY_DIR=tmp)
            out = subprocess.check_output(
                ah_args("cards", "reviewer", "PUT replace update fields"),
                env=test_env(env), encoding="utf-8",
            )
            self.assertIn("# Shared Code Review Protocol", out)
            self.assertIn("full-replace-update-drops-fields", out)

            hit_out = subprocess.check_output(
                ah_args("hit", "reviewer", "full-replace-update-drops-fields", "--note", "test hit"),
                env=test_env(env), encoding="utf-8",
            )
            self.assertIn("Recorded hit: reviewer -> bitter_lessons/full-replace-update-drops-fields", hit_out)
            hits_file = Path(tmp) / "memory-hits.jsonl"
            self.assertTrue(hits_file.is_file())


class TestGuardHook(unittest.TestCase):
    def test_only_local_settings_can_allow_extra_env_suffixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = root / ".harness" / "settings.json"
            cfg.parent.mkdir()
            cmd = "cat .env.demo"
            for data in ([], {"not_secrets": "demo"}, {"not_secrets": 5}):
                cfg.write_text(json.dumps(data))
                self.assertIsNotNone(guard.check_command(cmd, guard.load_not_secrets(root)))
            cfg.write_text(json.dumps({"not_secrets": [".demo"]}))
            self.assertIsNone(guard.check_command(cmd, guard.load_not_secrets(root)))
            cfg.rename(root / "elsewhere")
            file_link(cfg, root / "elsewhere")
            self.assertIsNotNone(guard.check_command(cmd, guard.load_not_secrets(root)))

    def test_linked_directory_cannot_allow_extra_env_suffixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside"
            outside.mkdir()
            (outside / "settings.json").write_text(json.dumps({"not_secrets": [".demo"]}))
            directory_link(root / ".harness", outside)
            self.assertIsNotNone(guard.check_command("cat .env.demo", guard.load_not_secrets(root)))

    def test_blocks_catastrophic_commands(self):
        safe = set(guard.SAFE_ENV_SUFFIXES)
        blocked = [
            "rm -rf .git",
            "rm -r /tmp/example/repo/.git",
            "bash -lc 'cd /tmp/x && rm -rf .git'",
            "python3 -c \"import shutil; shutil.rmtree('.git')\"",
            "find . -name .git -delete",
            "git push --force origin main",
            "git commit -m x && python3 - <<'PY'\nshutil.rmtree('.git')\nPY",
            "python3 - <<'PY'\nshutil.rmtree('.git')\nPY",
            "git push --force -o --dry-run origin HEAD",
            "git push --force --push-option --dry-run origin HEAD",
            "git push -nf --no-dry-run origin main",
            "git push -uf origin main", "git checkout HEAD .", "git checkout -- ./",
            "git restore ./", "cat <.env",
            "git push -f",
            "git -C /tmp/repo push --force-with-lease",
            "git push origin +main",
            "git reset --hard HEAD~1",
            "git clean -fd -enode_modules", "git clean -fde.venv", "git clean -fd -e -n",
            "git clean -fd",
            "git checkout -f",
            "git checkout -- .",
            "git restore .",
            "cat .env",
            "head -n 20 services/api/.env.production",
            "grep API_KEY .env.local",
        ]
        for cmd in blocked:
            with self.subTest(cmd=cmd):
                reason = guard.check_command(cmd, safe)
                self.assertIsNotNone(reason, f"Expected command to be blocked: {cmd}")

    def test_allows_legitimate_workflow_commands(self):
        safe = set(guard.SAFE_ENV_SUFFIXES)
        allowed = [
            'git commit -m "docs: explain why rm -rf .git and git push --force are blocked"',
            'git commit -m "chained text: foo && rm -rf .git && git reset --hard"',
            "git commit -F - <<'EOF'\nNever run git reset --hard or cat .env\nEOF",
            "cd subproject && git switch -c feat/example && git status",
            'time -p git commit -m "feat: normal wrapped commit"',
            "git commit -m \"test shutil.rmtree('.git')\"",
            "git commit -F - <<'EOF'\nexample shutil.rmtree('.git')\nEOF",
            "git push -u origin feature/fix", "git push -ofoo origin main",
            "git restore --staged ./", "cat <.env.example",
            "rg -F \"shutil.rmtree('.git')\" tests/",
            "cat > notes.md <<'EOF'\nshutil.rmtree('.git')\nEOF",
            "if [ -f .env ]; then echo exists; fi",
            "git push -nf origin HEAD", "git push --force --dry-run",
            "git clean -i -e*.pdf", "git clean -nd",
            'git commit -am "fix: config/.env"', 'git commit -m"config/.env"',
            "git -C repo commit -F - <<'EOF'\nshutil.rmtree('.git')\nEOF",
            "git restore --staged .",
            "git checkout -- src/app.py",
            "git push -u origin feat/example",
            "cat .env.example",
            "cat .env.test",
            "cp .env.example .env",
            "ls -la .env",
            "git check-ignore -q .env",
            "rg --glob '!.env' token src/",
            "pytest -q tests/",
        ]
        for cmd in allowed:
            with self.subTest(cmd=cmd):
                reason = guard.check_command(cmd, safe)
                self.assertIsNone(reason, f"False positive on safe command {cmd!r}: {reason}")

    def test_client_protocols_and_session_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "-C", tmp, "init", "-q"], check=True)
            (repo / "PROGRESS.md").write_text(
                "# Progress\n\n## Current\nПеревірка пройшла.\n\n## Next\nShip release.\n\n## Archive\nOld stuff.\n",
                encoding="utf-8",
            )
            (repo / "dirty.txt").write_text("hello\n", encoding="utf-8")

            # Antigravity SessionStart
            res_agy = subprocess.run(
                [sys.executable, "-I", "-B", str(HOOKS / "guard.py"), "antigravity", "session-start"],
                input=json.dumps({"workspacePaths": [tmp]}),
                capture_output=True, text=True, check=True,
            )
            payload = json.loads(res_agy.stdout)
            msg = payload["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Agent Harness:", msg)
            self.assertIn("dirty.txt", msg)
            self.assertIn("## Current", msg)
            self.assertIn("Перевірка пройшла.", msg)
            self.assertNotIn("Old stuff.", msg)

            # Antigravity PreToolUse deny & allow
            deny_agy = subprocess.run(
                [sys.executable, "-I", "-B", str(HOOKS / "guard.py"), "antigravity", "pre-command"],
                input=json.dumps({"workspacePaths": [tmp], "toolCall": {"args": {"CommandLine": "rm -rf .git"}}}),
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(deny_agy.stdout)["decision"], "deny")

            allow_agy = subprocess.run(
                [sys.executable, "-I", "-B", str(HOOKS / "guard.py"), "antigravity", "pre-command"],
                input=json.dumps({"workspacePaths": [tmp], "toolCall": {"args": {"CommandLine": "git status"}}}),
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(allow_agy.stdout)["decision"], "allow")

            # Claude/Codex PreToolUse deny & allow
            deny_claude = subprocess.run(
                [sys.executable, "-I", "-B", str(HOOKS / "guard.py"), "claude", "pre-command"],
                input=json.dumps({"cwd": tmp, "tool_input": {"command": "git reset --hard"}}),
                capture_output=True, text=True, check=True,
            )
            out_c = json.loads(deny_claude.stdout)
            self.assertEqual(out_c["hookSpecificOutput"]["permissionDecision"], "deny")

            allow_claude = subprocess.run(
                [sys.executable, "-I", "-B", str(HOOKS / "guard.py"), "claude", "pre-command"],
                input=json.dumps({"cwd": tmp, "tool_input": {"command": "git status"}}),
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(allow_claude.stdout.strip(), "")


class TestInstallerAndProfiles(unittest.TestCase):
    def test_published_commands_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Agent & Профіль"
            root.mkdir()
            for name in ("core", "specialists"):
                directory_link(root / name, ROOT / name)
            with mock.patch.object(install, "HOME_KERNEL", root), mock.patch.object(
                install, "GUARD_SCRIPT", root / "core/hooks/guard.py"
            ):
                hooks = install.render_hook_config("claude")["hooks"]
                guard_cmd = hooks["PreToolUse"][0]["hooks"][0]["command"]
                profile = install.render_native_profile("claude", "reviewer")
                memory_cmd = next(line for line in profile.splitlines() if " bundle reviewer --tags acceptance" in line)
            env = test_env(dict(os.environ, HARNESS_MEMORY_DIR=tmp))
            for command in (guard_cmd, memory_cmd):
                self.assertIn(root.as_posix(), command)
                if os.name == "nt":
                    if command == guard_cmd:
                        self.assertTrue(command.startswith(f'"{Path(sys.executable).as_posix()}" '))
                        (Path(tmp) / "python.exe").write_bytes(b"shadow")
                    else:
                        (Path(tmp) / "python.exe").unlink()
                        self.assertTrue(command.startswith("python.exe -I -B -X utf8 "))
                result = subprocess.run(command, shell=True, cwd=tmp, env=env, encoding="utf-8",
                                        input=json.dumps({"cwd": tmp, "tool_input": {"command": "git reset --hard"}}),
                                        capture_output=True, check=True)
                if command == guard_cmd:
                    self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
                else:
                    self.assertIn("## Card:", result.stdout)

    def test_windows_upgrade_preserves_custom_hook(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            with mock.patch.object(install, "WINDOWS", False), mock.patch.object(install, "PYTHON", "python3 -I -B"):
                old = install.render_hook_config("claude")
            custom = {"matcher": "Bash", "hooks": [{"type": "command", "command": "custom"}]}
            old["hooks"]["PreToolUse"].append(custom)
            dst.write_text(json.dumps(old))
            with mock.patch.object(install, "WINDOWS", True), mock.patch.object(install, "PYTHON", "python.exe -I -B -X utf8"):
                hooks = install.merge_hooks(dst, "claude", False)["hooks"]
                self.assertEqual(len(hooks["SessionStart"]), 1)
                other, updated = hooks["PreToolUse"]
                self.assertEqual(other, custom)
                self.assertEqual(updated["matcher"], "Bash|PowerShell")
                self.assertTrue(updated["hooks"][0]["command"].startswith(install._hook_python()))
                self.assertEqual(install.render_hook_config("codex")["hooks"]["PreToolUse"][0]["matcher"], "Bash")

    def test_windows_interpreter_move(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(install, "WINDOWS", True):
            for client in install.CLIENTS:
                dst = Path(tmp) / (client + ".json")
                with mock.patch.object(sys, "executable", "C:/Python 312/python.exe"):
                    dst.write_text(json.dumps(install.render_hook_config(client)))
                with mock.patch.object(sys, "executable", "D:/Python 313/python.exe"):
                    self.assertEqual(install.merge_hooks(dst, client, True),
                                     install.render_hook_config(client, start_only=True))

    def test_windows_expansion_rejected_before_writing(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(install, "WINDOWS", True):
            for char in "$`%!":
                with mock.patch.object(install, "HOME_KERNEL", Path("C:/repo" + char)):
                    with self.assertRaisesRegex(ValueError, "Windows installation path"):
                        install.install_global(["codex"], target_home=home)
            self.assertEqual(list(Path(home).iterdir()), [])

    def test_junction_fallback_only_for_missing_privilege(self):
        denied = OSError("no symlink privilege")
        denied.winerror = 1314
        with tempfile.TemporaryDirectory() as home, mock.patch.object(install, "WINDOWS", True), \
                mock.patch.object(Path, "symlink_to", side_effect=denied):
            link = Path(home) / "skill"
            if os.name == "nt":
                install.install_global(["codex"], target_home=home)
                link = install.client_paths(home)["skills"]["codex"]
                self.assertFalse(link.is_symlink())
                self.assertIn("OK (", install.install_global(["codex"], target_home=home))
            else:
                api = mock.Mock(CreateJunction=os.symlink)
                with mock.patch.dict(sys.modules, {"_winapi": api}):
                    install._link_entry(link)
            self.assertEqual(link.resolve(), ROOT / "entry")
            denied.winerror = 5
            with self.assertRaises(OSError):
                install._link_entry(Path(home) / "other")

    def test_windows_relink_failure_restores_old_link(self):
        with tempfile.TemporaryDirectory() as home:
            old = Path(home) / "old"
            old.mkdir()
            link = Path(home) / "skill"
            directory_link(link, old)
            rename = Path.rename

            def interrupt(src, dst):
                if src.suffix == ".tmp":
                    raise OSError("interrupted")
                return rename(src, dst)

            with mock.patch.object(install, "WINDOWS", True), mock.patch.object(Path, "rename", interrupt):
                with self.assertRaisesRegex(OSError, "interrupted"):
                    install._relink_entry(link)
            self.assertEqual(link.resolve(), old.resolve())
            self.assertEqual(set(Path(home).iterdir()), {old, link})

    def test_hook_directory_link_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside"
            outside.mkdir()
            directory_link(root / ".codex", outside)
            with self.assertRaisesRegex(ValueError, "symlink or junction"):
                install.install_project_hooks(root, ["codex"])
            self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipIf(os.name == "nt", "POSIX shell escaping")
    def test_shell_metacharacters_in_checkout_are_literal(self):
        def script_arg(command):
            # Capture argv with a shell function instead of running the generated script.
            probe = 'python3() { printf "%s" "$3"; }\n'
            return subprocess.check_output(["sh", "-c", probe + command], text=True)

        root = Path("/tmp/space ' \\ $HOME $(printf expansion) `printf substitution` \"end\"")
        guard = root / "core/hooks/guard.py"
        with tempfile.TemporaryDirectory() as project:
            with mock.patch.object(install, "HOME_KERNEL", root), mock.patch.object(install, "GUARD_SCRIPT", guard):
                install.install_project_hooks(project, install.CLIENTS)
                for client, file in install.PROJECT_HOOK_FILES.items():
                    data = json.loads((Path(project) / file).read_text())
                    if client == "antigravity":
                        start = data["agent-harness-start"]["SessionStart"][0]
                        check = data["agent-harness-guard"]["PreToolUse"][0]["hooks"][0]
                    else:
                        start = data["hooks"]["SessionStart"][0]["hooks"][0]
                        check = data["hooks"]["PreToolUse"][0]["hooks"][0]
                    for hook in (start, check):
                        self.assertEqual(script_arg(hook["command"]), str(guard))
                    for role in install.AGENT_ROLES:
                        profile = install.render_native_profile(client, role)
                        if client == "codex":
                            profile = json.loads(profile.split("developer_instructions = ", 1)[1])
                        commands = [line for line in profile.splitlines() if line.startswith("python3 ")]
                        self.assertTrue(commands)
                        for command in commands:
                            self.assertEqual(script_arg(command), str(root / "core/scripts/memory.py"))
            install.install_project_hooks(project, install.CLIENTS, start_only=True)
            for file in install.PROJECT_HOOK_FILES.values():
                content = (Path(project) / file).read_text()
                self.assertEqual(content.count("session-start"), 1)
                self.assertNotIn("pre-command", content)
                self.assertNotIn("expansion", content)

    def test_dry_run_and_install_agree_on_skill_directory(self):
        with tempfile.TemporaryDirectory() as home:
            for client, dst in install.client_paths(home)["skills"].items():
                dst.mkdir(parents=True)
                for dry in (True, False):
                    with self.assertRaisesRegex(ValueError, "non-symlink"):
                        install.install_global([client], target_home=home, force=True, dry_run=dry)
                self.assertTrue(dst.is_dir())

    def test_hook_settings_survive_failed_replace(self):
        with tempfile.TemporaryDirectory() as root:
            for client, name in install.PROJECT_HOOK_FILES.items():
                with self.subTest(client=client):
                    dst = Path(root) / name
                    dst.parent.mkdir(parents=True)
                    old = b'{"custom": true}'
                    dst.write_bytes(old)
                    dst.chmod(0o600)
                    mode = dst.stat().st_mode
                    with mock.patch.object(install.os, "replace", side_effect=OSError("interrupted")):
                        with self.assertRaisesRegex(OSError, "interrupted"):
                            install.install_project_hooks(root, [client], start_only=True)
                    self.assertEqual(dst.read_bytes(), old)
                    self.assertEqual(list(dst.parent.iterdir()), [dst])
                    install.install_project_hooks(root, [client], start_only=True)
                    self.assertTrue(json.loads(dst.read_text())["custom"])
                    self.assertEqual(dst.stat().st_mode, mode)

    def test_user_mentions_are_not_ownership_markers(self):
        with tempfile.TemporaryDirectory() as home:
            folder = install.client_paths(home)["agents"]["claude"]
            folder.mkdir(parents=True)
            data = "My notes on agent-harness\n"
            for role in install.AGENT_ROLES:
                (folder / f"ah-{role}.md").write_text(data)
            for dry in (True, False):
                report = install.install_global(["claude"], target_home=home, dry_run=dry)
                self.assertIn("skipped unmanaged", report)
                self.assertNotIn("wrote", report)
                self.assertNotIn("would write", report)
                self.assertIn("no profiles", report)
            for role in install.AGENT_ROLES:
                self.assertEqual((folder / f"ah-{role}.md").read_text(), data)

    def test_write_interruption_preserves_old_profile_and_permissions(self):
        def limit_write():
            import resource
            resource.setrlimit(resource.RLIMIT_FSIZE, (128, 128))

        with tempfile.TemporaryDirectory() as home:
            cmd = ah_args("install", "--clients", "all", "--target-home", home)
            subprocess.run(cmd, check=True, capture_output=True)
            dirs = install.client_paths(home)["agents"]
            for client, folder in dirs.items():
                with self.subTest(client=client):
                    path = next(folder.glob("ah-reviewer.*"))
                    expected = path.read_bytes()
                    previous = expected + b"\n# previous version\n"
                    path.write_bytes(previous)
                    path.chmod(0o640)
                    before = set(folder.iterdir())
                    mode = path.stat().st_mode
                    if os.name == "nt":
                        # Windows has no RLIMIT_FSIZE. Fail encoding during stream.write.
                        with mock.patch.object(install, "render_native_profile", return_value="\ud800"):
                            with self.assertRaises(UnicodeEncodeError):
                                install.install_global([client], target_home=home)
                    else:
                        result = subprocess.run(ah_args("install", "--clients", client, "--target-home", home),
                                                capture_output=True, preexec_fn=limit_write)
                        self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(path.read_bytes(), previous)
                    self.assertEqual(set(folder.iterdir()), before)
                    install.install_global([client], target_home=home)
                    self.assertEqual(path.read_bytes(), expected)
                    self.assertEqual(path.stat().st_mode, mode)

    def test_second_profile_failure_keeps_first_update(self):
        with tempfile.TemporaryDirectory() as home:
            install.install_global(["codex"], target_home=home)
            folder = install.client_paths(home)["agents"]["codex"]
            first, second, third = [folder / f"ah-{role}.toml" for role in install.AGENT_ROLES]
            for p in (first, second, third):
                p.write_bytes(p.read_bytes() + b"# old\n")
            previous = {p: p.read_bytes() for p in (second, third)}
            replace = os.replace

            def interrupt(src, dst):
                if dst == second:
                    raise KeyboardInterrupt
                replace(src, dst)

            with mock.patch.object(install.os, "replace", side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    install.install_global(["codex"], target_home=home)
            self.assertEqual(first.read_text(), install.render_native_profile("codex", "reviewer"))
            self.assertEqual(set(folder.iterdir()), {first, second, third})
            for p, data in previous.items():
                self.assertEqual(p.read_bytes(), data)

    def test_replace_failure_preserves_symlink_and_target(self):
        with tempfile.TemporaryDirectory() as home:
            folder = install.client_paths(home)["agents"]["codex"]
            folder.mkdir(parents=True)
            target = Path(home) / "agent-harness-notes"
            target.write_text("custom")
            link = folder / "ah-reviewer.toml"
            file_link(link, target)
            install.install_global(["codex"], target_home=home)
            self.assertTrue(link.is_symlink())
            before = set(folder.iterdir())
            with mock.patch.object(install.os, "replace", side_effect=OSError("interrupted")):
                with self.assertRaisesRegex(OSError, "interrupted"):
                    install.install_global(["codex"], target_home=home, force=True)
            self.assertTrue(link.is_symlink())
            self.assertEqual(set(folder.iterdir()), before)
            install.install_global(["codex"], target_home=home, force=True)
            self.assertFalse(link.is_symlink())
            self.assertEqual(target.read_text(), "custom")

    def test_profile_generation_and_no_edit_stop_hooks(self):
        with tempfile.TemporaryDirectory() as fake_home:
            home = Path(fake_home)
            claude_agents = home / ".claude" / "agents"
            claude_agents.mkdir(parents=True)
            (claude_agents / "my-custom-agent.md").write_text("# User custom agent\n", encoding="utf-8")

            install.install_global(
                ["antigravity", "claude", "codex"],
                target_home=home,
                force=True,
            )
            self.assertTrue((claude_agents / "my-custom-agent.md").exists())

            for client, rel in (
                ("antigravity", ".gemini/config/agents/ah-reviewer.md"),
                ("claude", ".claude/agents/ah-reviewer.md"),
                ("codex", ".codex/agents/ah-reviewer.toml"),
            ):
                prof = (home / rel).read_text(encoding="utf-8")
                self.assertIn(ROOT.as_posix(), prof)
                self.assertNotIn("{AH_ROOT}", prof)
                self.assertIn("# agent-harness", prof.splitlines()[:2])

            # Verify hook configs have ZERO Edit/Write/Stop hooks across all 3 clients
            for client in ("antigravity", "claude", "codex"):
                cfg_text = json.dumps(install.render_hook_config(client))
                for forbidden in ("Stop", "pre-edit", "post-edit", "scope", "apply_patch", "write_file", "Edit"):
                    self.assertNotIn(forbidden, cfg_text, f"{client} hook config still mentions {forbidden}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

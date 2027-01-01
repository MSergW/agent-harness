#!/usr/bin/env python3
"""Install the global Agent Harness skill, specialist profiles and optional project hooks."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys

HOME_KERNEL = Path(__file__).resolve().parents[2]
CORE = HOME_KERNEL / "core"
ENTRY_DIR = HOME_KERNEL / "entry"
AGENTS_SRC = CORE / "agents"
GUARD_SCRIPT = CORE / "hooks" / "guard.py"

CLIENTS = ("antigravity", "claude", "codex")
AGENT_ROLES = ("reviewer", "plan-critic", "security-reviewer")
MANAGED_MARKER = "agent-harness"
WINDOWS = os.name == "nt"
PYTHON = "python.exe -I -B -X utf8" if WINDOWS else "python3 -I -B"


def _double_quoted_path(path):
    """Escape a path inside the double quotes in hook and profile templates."""
    text = path.as_posix()
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        raise ValueError("control characters in the installation path")
    if WINDOWS and any(c in text for c in '$`%!"'):
        # These can expand even in double quotes, with different escapes in each shell.
        raise ValueError('Windows installation path cannot contain $, `, %, ! or "')
    return re.sub(r'[\\$"`]', lambda match: "\\" + match[0], text)


def parse_agent_source(role):
    path = AGENTS_SRC / f"{role}.md"
    if not path.is_file():
        raise ValueError(f"missing agent source: {path}")
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise ValueError(f"missing frontmatter in {path}")
    _, rest = raw.split("---\n", 1)
    header_text, sep, body = rest.partition("\n---\n")
    if not sep or not body.strip():
        raise ValueError(f"invalid frontmatter separator or empty body in {path}")
    meta = {}
    for line in header_text.splitlines():
        if not line.strip() or ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip().strip('"')
    rendered_body = body.strip().replace("python3 -I -B", PYTHON).replace("{AH_ROOT}", _double_quoted_path(HOME_KERNEL))
    return meta, rendered_body


def _toml_escape(text):
    return json.dumps(text, ensure_ascii=False)


def claude_profile_model(meta):
    return meta.get("model_claude", "opus")


def render_native_profile(client, role):
    meta, body = parse_agent_source(role)
    name = f"ah-{role}"
    desc = meta["description"]
    if client == "antigravity":
        tools = meta.get("tools_antigravity", "[read_file, list_dir, grep_search, find_by_name, run_command]")
        return (
            f"---\n"
            f"# {MANAGED_MARKER}\n"
            f"name: {name}\n"
            f"description: {json.dumps(desc, ensure_ascii=False)}\n"
            f"mainAgent: false\n"
            f"subagent: true\n"
            f"model: inherit\n"
            f"commandExecutionPolicy: sandbox\n"
            f"tools: {tools}\n"
            f"---\n\n"
            f"{body}\n"
        )
    if client == "claude":
        tools = meta.get("tools_claude", "Read, Grep, Glob, Bash")
        model = claude_profile_model(meta)
        return (
            f"---\n"
            f"# {MANAGED_MARKER}\n"
            f"name: {name}\n"
            f"description: {json.dumps(desc, ensure_ascii=False)}\n"
            f"tools: {tools}\n"
            f"model: {model}\n"
            f"---\n\n"
            f"{body}\n"
        )
    if client == "codex":
        return (
            f"# {MANAGED_MARKER}\n"
            f"name = {_toml_escape(name)}\n"
            f"description = {_toml_escape(desc)}\n"
            f"developer_instructions = {_toml_escape(body)}\n"
        )
    raise ValueError(f"unsupported client: {client}")


def client_paths(target_home):
    home = Path(target_home).expanduser().resolve() if target_home else Path.home()
    claude_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (home / ".claude")) if target_home is None else (home / ".claude")
    codex_dir = Path(os.environ.get("CODEX_HOME") or (home / ".codex")) if target_home is None else (home / ".codex")
    return {
        "skills": {
            "antigravity": home / ".gemini" / "config" / "skills" / "agent-harness",
            "claude": claude_dir / "skills" / "agent-harness",
            "codex": home / ".agents" / "skills" / "agent-harness",
        },
        "agents": {
            "antigravity": home / ".gemini" / "config" / "agents",
            "claude": claude_dir / "agents",
            "codex": codex_dir / "agents",
        },
    }


def _hook_python():
    if WINDOWS:
        # A Windows command host may search the untrusted working tree first.
        return f'"{_double_quoted_path(Path(sys.executable))}" -I -B -X utf8'
    return PYTHON


def _full_hooks(client):
    python = _hook_python()
    guard = _double_quoted_path(GUARD_SCRIPT)
    if client == "antigravity":
        return {
            "agent-harness-start": {
                "SessionStart": [
                    {
                        "type": "command",
                        "command": f'{python} "{guard}" antigravity session-start',
                        "timeout": 5,
                    }
                ]
            },
            "agent-harness-guard": {
                "PreToolUse": [
                    {
                        "matcher": "^run_command$",
                        "hooks": [
                            {
                                "type": "command",
                                "command": f'{python} "{guard}" antigravity pre-command',
                                "timeout": 5,
                            }
                        ],
                    }
                ]
            },
        }
    if client in ("claude", "codex"):
        start_entry = {
            "type": "command",
            "command": f'{python} "{guard}" {client} session-start',
            "timeout": 5,
        }
        if client == "codex":
            start_entry["statusMessage"] = "Loading repo state"
        return {
            "hooks": {
                "SessionStart": [{"hooks": [start_entry]}],
                "PreToolUse": [
                    {
                        "matcher": "Bash|PowerShell" if WINDOWS and client == "claude" else "Bash",
                        "hooks": [
                            {
                                "type": "command",
                                "command": f'{python} "{guard}" {client} pre-command',
                                "timeout": 5,
                            }
                        ],
                    }
                ],
            }
        }
    raise ValueError(f"unsupported client: {client}")


PROJECT_HOOK_FILES = {
    "antigravity": ".agents/hooks.json",
    "claude": ".claude/settings.local.json",
    "codex": ".codex/hooks.json",
}


def parse_clients(raw):
    if not raw or raw.strip().lower() == "all":
        return list(CLIENTS)
    out = []
    for item in raw.split(","):
        c = item.strip().lower()
        if not c:
            continue
        if c not in CLIENTS:
            raise ValueError(f"unknown client '{c}'; choose from {', '.join(CLIENTS)}")
        if c not in out:
            out.append(c)
    if not out:
        raise ValueError("no clients selected")
    return out


def _is_managed_profile(path):
    if path.is_symlink() or not path.is_file():
        return False
    if path.suffix == ".toml":
        marker = f'# {MANAGED_MARKER}\nname = "{path.stem}"\n'
    else:
        marker = f"---\n# {MANAGED_MARKER}\nname: {path.stem}\n"
    with path.open(encoding="utf-8", errors="replace") as stream:
        return stream.read(len(marker)) == marker


def _write_atomic(dst, content):
    # Publish only after close succeeds. Replace a link itself, never its target.
    tmp = dst.with_name(f".{dst.name}.{secrets.token_hex(8)}.tmp")
    stream = tmp.open("x", encoding="utf-8")
    try:
        with stream:
            if hasattr(os, "fchmod") and not dst.is_symlink() and dst.is_file():
                os.fchmod(stream.fileno(), dst.stat().st_mode & 0o777)
            stream.write(content)
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)


def _is_link(path):
    if path.is_symlink():
        return True
    if WINDOWS:
        try:
            return getattr(path.lstat(), "st_reparse_tag", None) == stat.IO_REPARSE_TAG_MOUNT_POINT
        except FileNotFoundError:
            pass
    return False


def _link_entry(dst):
    try:
        dst.symlink_to(ENTRY_DIR, target_is_directory=True)
    except OSError as error:
        if not WINDOWS or getattr(error, "winerror", None) != 1314:
            raise
        # CPython's native junction API needs no symlink privilege or shell.
        import _winapi
        _winapi.CreateJunction(str(ENTRY_DIR), str(dst.absolute()))


def _remove_link(path):
    if path.is_symlink():
        path.unlink()
    elif _is_link(path):
        path.rmdir()  # Remove only the junction itself.


def _relink_entry(dst):
    tmp = dst.with_name(f".{dst.name}.{secrets.token_hex(8)}.tmp")
    _link_entry(tmp)
    try:
        if not WINDOWS:
            os.replace(tmp, dst)
            return
        # Windows cannot replace a directory link in place. Keep the old
        # link until publication succeeds, and never overwrite a new arrival.
        backup = tmp.with_suffix(".old")
        dst.rename(backup)
        try:
            tmp.rename(dst)
        except BaseException:
            backup.rename(dst)
            raise
        _remove_link(backup)
    finally:
        _remove_link(tmp)


def install_global(clients, *, target_home=None, force=False, dry_run=False):
    home = Path(target_home).expanduser().resolve() if target_home else Path.home()
    _double_quoted_path(HOME_KERNEL)  # Validate before creating links.
    dirs = client_paths(target_home)
    lines = [f"Agent Harness root: {HOME_KERNEL}", f"Target home:       {home}"]

    skipped_clients = set()
    lines.append("\n1. Global skill links (agent-harness -> entry/):")
    for client in clients:
        dst = dirs["skills"][client]
        if os.path.lexists(dst):
            if _is_link(dst) and dst.resolve() == ENTRY_DIR.resolve():
                lines.append(f"  [{client:11s}] OK ({dst} -> {ENTRY_DIR})")
                continue
            if not force:
                skipped_clients.add(client)
                lines.append(f"  [{client:11s}] SKIP (exists and points elsewhere: {dst}; pass --force to relink)")
                continue
            if not _is_link(dst):
                raise ValueError(f"refusing to delete non-symlink directory {dst}; remove it manually first")
        if dry_run:
            lines.append(f"  [{client:11s}] would link {dst} -> {ENTRY_DIR}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if force and _is_link(dst):
                _relink_entry(dst)
            else:
                _link_entry(dst)
            lines.append(f"  [{client:11s}] LINKED ({dst} -> {ENTRY_DIR})")

    lines.append("\n2. Native specialist profiles (generated from core/agents/*.md):")
    for client in clients:
        if client in skipped_clients:
            lines.append(f"  [{client:11s}] SKIP profiles (skill link unchanged)")
            continue
        agent_dir = dirs["agents"][client]
        ext = ".toml" if client == "codex" else ".md"
        if not dry_run:
            agent_dir.mkdir(parents=True, exist_ok=True)
        installed = []
        skipped = []
        for role in AGENT_ROLES:
            dst = agent_dir / f"ah-{role}{ext}"
            content = render_native_profile(client, role)
            if os.path.lexists(dst) and not force and not _is_managed_profile(dst):
                skipped.append(dst.name)
                continue
            if not dry_run:
                _write_atomic(dst, content)
            installed.append(dst.name)
        verb = "would write" if dry_run else "wrote"
        summary = f"{verb} {', '.join(installed)}" if installed else "no profiles selected"
        msg = f"  [{client:11s}] {summary}"
        if skipped:
            msg += f"; skipped unmanaged: {', '.join(skipped)}"
        lines.append(msg)

    return "\n".join(lines)


def _notice_group():
    script = _double_quoted_path(HOME_KERNEL / "core/hooks/attempt.py")
    return {
        "matcher": "^(Agent|Bash)$",
        "hooks": [{
            "type": "command",
            "command": f'/usr/bin/python3 -I -B -X utf8 "{script}"',
            "timeout": 35,
        }],
    }


def _coordinate_group():
    script = _double_quoted_path(HOME_KERNEL / "core/hooks/coordinate.py")
    return {
        "hooks": [{
            "type": "command",
            "command": f'/usr/bin/python3 -I -B -X utf8 "{script}"',
            "timeout": 5,
        }],
    }


def _check_notice_options(clients, start_only, notices, coordinate):
    if (coordinate or notices is not None) and tuple(clients) != ("claude",):
        raise ValueError("--coordinate, --notices and --no-notices require --clients claude")
    if coordinate and notices is not None:
        raise ValueError("--coordinate conflicts with --notices and --no-notices")
    if (coordinate or notices) and start_only:
        raise ValueError("--coordinate and --notices conflict with --start-only")
    if (coordinate or notices) and sys.platform != "darwin":
        raise ValueError("Claude notices require macOS. Use --clients claude --no-notices to remove them.")


def render_hook_config(client, start_only=False, *, notices=None, coordinate=False):
    _check_notice_options([client], start_only, notices, coordinate)
    cfg = _full_hooks(client)
    if start_only:
        if client == "antigravity":
            del cfg["agent-harness-guard"]
        else:
            del cfg["hooks"]["PreToolUse"]
    elif coordinate or notices:
        cfg["hooks"]["PreToolUse"].append(_notice_group())
        if coordinate:
            cfg["hooks"]["SessionStart"].append(_coordinate_group())
    return cfg


def _generated_group(group, template):
    # Match the entire generated group, allowing the checkout root to move.
    try:
        command = group["hooks"][0]["command"]
    except (TypeError, KeyError, IndexError):
        return False
    if not isinstance(command, str):
        return False
    expected = template["hooks"][0]
    if expected["command"].endswith(" session-start"):
        timeout = group["hooks"][0].get("timeout")
        if type(timeout) is int and timeout > 0:
            expected = dict(expected, timeout=timeout)
    # Recognize the previous Bash-only, python3 template during Windows upgrades.
    if WINDOWS and command.startswith("python3 -I -B "):
        expected = dict(expected, command=expected["command"].replace(_hook_python(), "python3 -I -B", 1))
        if template.get("matcher") == "Bash|PowerShell":
            template = dict(template, matcher="Bash")
    elif WINDOWS and expected["command"].startswith(_hook_python()):
        # A Python upgrade can move the interpreter independently of the checkout.
        previous = re.match(r'"[a-zA-Z]:/[^"\\$\x60%!\x00-\x1f]*/python(?:[0-9.]+)?\.exe"', command, re.I)
        if previous:
            expected = dict(expected, command=expected["command"].replace(
                _hook_python(), previous[0] + " -I -B -X utf8", 1))
    # Only accept a literal path with the same escaping the installer emits.
    # Only the script can move. A path such as /usr may also prefix the interpreter.
    root = re.escape('"' + _double_quoted_path(HOME_KERNEL / "core/hooks"))
    prefix = r"(?:[A-Za-z]:)?/" if WINDOWS else "/"
    pattern = re.escape(expected["command"]).replace(
        root, '"' + prefix + r'(?:[^"\\$`\x00-\x1f\x7f]|\\[\\$"`])+/core/hooks')
    return bool(re.fullmatch(pattern, command)) and group == {
        **template, "hooks": [{**expected, "command": command}]
    }


def start_template(groups, template):
    """Preserve a locally adjusted SessionStart timeout, even across a move."""
    default = template["hooks"][0]
    for group in groups:
        if _generated_group(group, template):
            timeout = group["hooks"][0]["timeout"]
            if timeout != default["timeout"]:
                return {"hooks": [dict(default, timeout=timeout)]}
    return template


def _unique_settings(pairs):
    settings = {}
    for key, value in pairs:
        if key in settings:
            raise ValueError(f"duplicate settings key: {key}")
        settings[key] = value
    return settings


def _remove_generated(hooks, event, template):
    groups = hooks.get(event)
    if not isinstance(groups, list):
        return False  # The merge validates event types before writing.
    hooks[event] = [group for group in groups if not _generated_group(group, template)]
    return len(hooks[event]) != len(groups)


def merge_hooks(dst, client, start_only, *, notices=None, coordinate=False):
    if dst.is_symlink():
        raise ValueError(f"refusing to overwrite symlink: {dst}")
    data = json.loads(dst.read_text(encoding="utf-8"), object_pairs_hook=_unique_settings) if dst.exists() else {}
    if not isinstance(data, dict):
        raise ValueError(f"expected settings object: {dst}")
    if client == "claude" and isinstance(data.get("hooks"), dict):
        had_coordinate = _remove_generated(data["hooks"], "SessionStart", _coordinate_group())
        had_notices = _remove_generated(data["hooks"], "PreToolUse", _notice_group())
        if notices is None and not coordinate and not start_only:
            # A normal reinstall refreshes both paths without changing the project's opt-in.
            if had_coordinate:
                coordinate = True
            elif had_notices:
                notices = True
    cfg = render_hook_config(client, start_only, notices=notices, coordinate=coordinate)
    if client == "antigravity":
        key = "agent-harness-start"
        if key in data:
            old = data[key]
            if not isinstance(old, dict) or set(old) != {"SessionStart"}:
                raise ValueError(f"review existing {key}")
            previous = {"hooks": old["SessionStart"]}
            adapted = start_template([previous], {"hooks": cfg[key]["SessionStart"]})
            if not _generated_group(previous, adapted):
                raise ValueError(f"review existing {key}")
            cfg[key]["SessionStart"] = adapted["hooks"]
        guard_key = "agent-harness-guard"
        if guard_key in data:
            guard = data[guard_key]
            template = _full_hooks(client)[guard_key]["PreToolUse"][0]
            if (not isinstance(guard, dict) or set(guard) != {"PreToolUse"}
                    or not isinstance(guard["PreToolUse"], list) or len(guard["PreToolUse"]) != 1
                    or not _generated_group(guard["PreToolUse"][0], template)):
                raise ValueError(f"review existing {guard_key}")
            del data[guard_key]
        data.update(cfg)
        return data

    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError(f"expected hooks object: {dst}")
    for event, managed in _full_hooks(client)["hooks"].items():
        groups = hooks.get(event, [])
        if not isinstance(groups, list):
            raise ValueError(f"expected {event} list: {dst}")
        if event == "SessionStart":
            cfg["hooks"][event][0] = start_template(groups, managed[0])
        keep = [group for group in groups if not _generated_group(group, managed[0])]
        keep.extend(cfg["hooks"].get(event, []))
        if keep:
            hooks[event] = keep
        else:
            hooks.pop(event, None)
    return data


def install_project_hooks(project_dir, clients, *, dry_run=False, start_only=False, notices=None, coordinate=False):
    _check_notice_options(clients, start_only, notices, coordinate)
    root = Path(project_dir).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"project directory does not exist: {root}")
    lines = [f"Project hooks target: {root}"]
    updates = {}
    for client in clients:
        dst = root / PROJECT_HOOK_FILES[client]
        if _is_link(dst.parent):
            raise ValueError(f"refusing to write through symlink or junction: {dst.parent}")
        cfg = merge_hooks(dst, client, start_only, notices=notices, coordinate=coordinate)
        updates[dst] = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"
    for dst, content in updates.items():
        lines.append(f"  {'would write' if dry_run else 'wrote'} {dst}")
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            _write_atomic(dst, content)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd")

    p_inst = sub.add_parser("global", help="Link global agent-harness skill and generate ah-* specialist profiles")
    p_inst.add_argument("--clients", default="all", help="all or comma-separated: antigravity,claude,codex")
    p_inst.add_argument("--target-home", default=None, help="Override HOME directory (for testing/isolated installs)")
    p_inst.add_argument("--force", action="store_true", help="Replace existing agent-harness skill link / ah-* profiles")
    p_inst.add_argument("--dry-run", action="store_true")

    p_hooks = sub.add_parser("hooks", allow_abbrev=False, help="Print or write project hook config")
    p_hooks.add_argument("--clients", default="all", help="all or comma-separated: antigravity,claude,codex")
    p_hooks.add_argument("--write", metavar="PROJECT_DIR", default=None, help="Write hook config files into PROJECT_DIR")
    p_hooks.add_argument("--start-only", action="store_true", help="Remove managed shell guard, notices and coordination")
    notices = p_hooks.add_mutually_exclusive_group()
    notices.add_argument("--coordinate", action="store_true",
                         help="Enable coordinator guidance and notices (dedicated macOS project, --clients claude)")
    notices.add_argument("--notices", action="store_true", default=None,
                         help="Enable attempt notices without coordination (macOS, --clients claude)")
    notices.add_argument("--no-notices", dest="notices", action="store_false",
                         help="Remove managed notices and coordination (--clients claude)")
    p_hooks.add_argument("--dry-run", action="store_true")

    # Default to `global` if run without a subcommand for convenience.
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        argv = ["global", *argv]
    args = parser.parse_args(argv)
    clients = parse_clients(args.clients)

    if args.cmd == "global":
        print(install_global(
            clients,
            target_home=args.target_home,
            force=args.force,
            dry_run=args.dry_run,
        ))
    elif args.cmd == "hooks":
        _check_notice_options(clients, args.start_only, args.notices, args.coordinate)
        if args.coordinate:
            print("Warning: an active batch restricts Agent calls project-wide, including other Claude sessions.",
                  file=sys.stderr)
        if args.coordinate or args.notices:
            print("Warning: headless sessions cannot show notices and will deny covered actions.", file=sys.stderr)
        if args.write:
            print(install_project_hooks(args.write, clients, dry_run=args.dry_run,
                                        start_only=args.start_only, notices=args.notices, coordinate=args.coordinate))
        else:
            for client in clients:
                if len(clients) > 1:
                    print(f"# === {client} ({PROJECT_HOOK_FILES[client]}) ===")
                cfg = render_hook_config(client, args.start_only, notices=args.notices, coordinate=args.coordinate)
                print(json.dumps(cfg, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as err:
        sys.exit(f"ah install: {err}")

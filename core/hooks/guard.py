#!/usr/bin/env python3
"""Minimalist hook for Agent Harness (Antigravity, Claude Code, Codex).

Supports ONLY two non-intrusive routes:
  1. session-start : concise repo state (branch, recent commits, dirty files, language, PROGRESS.md slice)
  2. pre-command   : optional safety fuse blocking irreversible accidents:
                     - deleting .git metadata (rm -rf .git, shutil.rmtree('.git'), find .git -delete)
                     - git push --force / -f / --mirror / +ref
                     - git reset --hard, git clean -f, git checkout -f / git restore . (full-tree wipe)
                     - dumping secret .env files to stdout (while allowing .env.example/.sample/.template/.test)

Zero Edit/Write locks, zero Stop hooks, zero scope files, zero branch pins, zero jq dependency.
"""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from urllib.request import url2pathname

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from executables import git_command
from links import redirected

CLIENTS = ("antigravity", "claude", "codex")
EVENTS = ("session-start", "pre-command")
SAFE_ENV_SUFFIXES = {"example", "sample", "template", "test", "defaults", "dist"}
SAFE_PATH_VERBS = {"ls", "stat", "test", "[", "[[", "echo", "printf", "touch", "basename", "dirname", "realpath"}
WRAPPERS = {"sudo", "env", "command", "nohup", "time", "nice"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}

HEREDOC_RE = re.compile(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?[^\n]*\n.*?\n\1(?=\n|$)", re.S)
INTERPRETER = re.compile(r"(?:python[0-9.]*|pypy[0-9.]*|node(?:js)?|bun|deno|ruby|perl|php)")
RMTREE_GIT_RE = re.compile(r"(?:rmtree|rmSync|rmdir)\s*\([^)]*(?:^|[/\"'\s])\.git(?:[/\"'\s)]|$)")


def git_out(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        res = subprocess.run(
            [git_command(), "-C", str(cwd), "--no-optional-locks", *args],
            env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2,
        )
        return res.stdout.strip() if res.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def find_repo_root(data, client):
    candidates = []
    if client == "antigravity":
        for p in data.get("workspacePaths") or ():
            if isinstance(p, str) and p:
                candidates.append(url2pathname(p[7:]) if p.startswith("file://") else p)
        args = (data.get("toolCall") or {}).get("args") or {}
        if isinstance(args.get("Cwd"), str) and args["Cwd"]:
            candidates.insert(0, args["Cwd"])
    if isinstance(data.get("cwd"), str) and data["cwd"]:
        candidates.append(data["cwd"])
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        candidates.append(os.environ["CLAUDE_PROJECT_DIR"])
    candidates.append(os.getcwd())

    for raw in candidates:
        p = Path(raw).expanduser()
        if not p.exists():
            continue
        p = p.resolve()
        for cur in (p, *p.parents):
            if (cur / ".git").exists():
                return cur
    return None


def load_not_secrets(root):
    extra = set(SAFE_ENV_SUFFIXES)
    if not root:
        return extra
    cfg_path = root / ".harness" / "settings.json"
    if not redirected(cfg_path.parent) and not redirected(cfg_path) and cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            suffixes = cfg.get("not_secrets") if isinstance(cfg, dict) else None
            if not isinstance(suffixes, list):
                return extra
            for item in suffixes:
                if isinstance(item, str) and item.strip():
                    extra.add(item.strip().lower().lstrip("."))
        except (OSError, ValueError):
            pass
    return extra


def is_secret_env_token(token, safe_suffixes):
    clean = token.strip().lstrip("@<").rstrip("/")
    if "=" in clean:
        _, _, clean = clean.partition("=")
    if clean.startswith((":!", ":(exclude")):
        return False
    name = Path(clean).name.lower()
    if name == ".env":
        return True
    if name.startswith(".env."):
        suffix = name[len(".env."):]
        return bool(suffix) and suffix not in safe_suffixes
    return False


def is_dot_git_target(token):
    clean = token.strip().rstrip("/")
    if not clean or clean.startswith("-"):
        return False
    parts = Path(clean).parts
    return any(part.lower() == ".git" for part in parts)


def strip_wrappers(tokens):
    i = 0
    while i < len(tokens):
        word = Path(tokens[i]).name
        if "=" in tokens[i] and not tokens[i].startswith("-") and i == 0:
            tokens = tokens[1:]
            continue
        if word in ("if", "then", "while", "!"):
            tokens = tokens[1:]
            continue
        if word in WRAPPERS:
            i += 1
            while i < len(tokens) and (tokens[i].startswith("-") or "=" in tokens[i]):
                i += 1
            tokens = tokens[i:]
            i = 0
            continue
        break
    return tokens


def split_unquoted_segments(cmd):
    """Split shell command on &&, ||, |, ;, or newline only outside single/double quotes."""
    buf = []
    quote = None
    escaped = False
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if escaped:
            buf.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\" and quote != "'":
            buf.append(ch)
            escaped = True
            i += 1
            continue
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if cmd[i:i + 2] in ("&&", "||"):
            yield "".join(buf)
            buf = []
            i += 2
            continue
        if ch in (";", "|", "\n"):
            yield "".join(buf)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    if buf:
        yield "".join(buf)


def tokenize_segments(cmd):
    stripped = HEREDOC_RE.sub("", cmd)
    for seg in split_unquoted_segments(stripped):
        seg = seg.strip()
        if not seg:
            continue
        try:
            words = shlex.split(seg, comments=True, posix=True)
        except ValueError:
            words = seg.split()
        if words:
            yield words


def check_git_tokens(args):
    # Skip global git flags before subcommand (-C DIR, -c k=v, --no-pager, etc.)
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-C", "-c", "--git-dir", "--work-tree"):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        break
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]

    if sub == "push":
        options = []
        tokens = iter(rest)
        for tok in tokens:
            if tok == "--":
                break
            if tok in ("-o", "--push-option", "--repo", "--receive-pack", "--exec"):
                next(tokens, None)
                continue
            options.append(tok)
        dry_run = False
        for tok in options:
            if tok == "--no-dry-run":
                dry_run = False
            elif tok == "--dry-run" or re.fullmatch(r"-[uvqnfd]*n[uvqnfd]*", tok):
                dry_run = True
        if dry_run:
            return None
        for tok in options + list(tokens):
            if (tok in ("--force", "--mirror") or tok.startswith("--force-with-lease")
                    or re.fullmatch(r"-[uvqnfd]*f[uvqnfd]*", tok)):
                return f"Blocked force-push (`git push {tok}`). Ask the owner to run history-rewriting pushes."
            if tok.startswith("+") and len(tok) > 1 and not tok.startswith("+0"):
                return f"Blocked force refspec (`git push {tok}`). Ask the owner before force-pushing."

    if sub == "reset" and "--hard" in rest:
        return "Blocked `git reset --hard` (destroys uncommitted work). Ask the owner first."

    if sub == "clean":
        has_force = has_dry = False
        tokens = iter(rest)
        for tok in tokens:
            if tok == "--":
                break
            if tok in ("-e", "--exclude"):
                next(tokens, None)
                continue
            flags, sep, pattern = tok[1:].partition("e") if re.match(r"^-[^-]", tok) else ("", "", "")
            if sep and not pattern:
                next(tokens, None)
            has_force |= tok == "--force" or "f" in flags
            has_dry |= tok == "--dry-run" or "n" in flags
        if has_force and not has_dry:
            return "Blocked `git clean -f` (permanently deletes untracked files). Run `git clean -n` or ask the owner."

    whole_tree = any(t.rstrip("/") == "." for t in rest)
    if sub == "checkout":
        if "-f" in rest or "--force" in rest or whole_tree:
            return "Blocked full working-tree discard (`git checkout -f / -- .`). Restore specific agreed paths or ask the owner."

    if sub == "restore":
        staged_only = ("--staged" in rest or "-S" in rest) and "--worktree" not in rest and "-W" not in rest
        if not staged_only and whole_tree:
            return "Blocked full working-tree discard (`git restore .`). Ask the owner first."

    return None


def check_command(cmd, safe_suffixes, depth=0):
    if not cmd or not cmd.strip() or depth > 3:
        return None

    # Also inspect Windows separators before POSIX shlex consumes them as escapes.
    if "\\" in cmd:
        hit = check_command(cmd.replace("\\", "/"), safe_suffixes, depth)
        if hit:
            return hit

    # Heredoc bodies disappear during tokenization. Only inspect scripts fed to an interpreter.
    for body in HEREDOC_RE.finditer(cmd):
        command = cmd[cmd.rfind("\n", 0, body.start()) + 1:body.start()]
        last = next(reversed(list(tokenize_segments(command))), [])
        target = strip_wrappers(last)
        if target and INTERPRETER.fullmatch(Path(target[0]).name) and RMTREE_GIT_RE.search(body[0]):
            return "Blocked deleting `.git` repository metadata in inline script."

    for raw_tokens in tokenize_segments(cmd):
        tokens = strip_wrappers(raw_tokens)
        if not tokens:
            continue
        if tokens[0] == "&" and len(tokens) > 1:
            tokens = tokens[1:]
        prog = Path(tokens[0]).name.lower().removesuffix(".exe")
        args = tokens[1:]

        if INTERPRETER.fullmatch(prog) and RMTREE_GIT_RE.search(" ".join(tokens)):
            return "Blocked deleting `.git` repository metadata in inline script."

        # Recurse into `bash -c "..."` / `sh -lc "..."`
        if prog in ("pwsh", "powershell"):
            for idx, flag in enumerate(args[:-1]):
                if flag.lower() in ("-c", "-command"):
                    hit = check_command(" ".join(args[idx + 1:]), safe_suffixes, depth + 1)
                    if hit:
                        return hit
                    break
        if prog in SHELLS:
            for idx, a in enumerate(args):
                if a.startswith("-") and "c" in a[1:] and idx + 1 < len(args):
                    hit = check_command(args[idx + 1], safe_suffixes, depth + 1)
                    if hit:
                        return hit

        deletes = ("rm", "rmdir", "unlink", "remove-item", "ri", "rd", "del", "erase")
        if prog in deletes + ("get-content", "gc", "cat", "type", "select-string", "sls"):
            args = [re.sub(r"^-(?:literal)?path:", "", item, flags=re.I)
                    for arg in args for item in arg.split(",") if item]
        if prog in deletes:
            for a in args:
                if is_dot_git_target(a):
                    return f"Blocked `{prog}` targeting `.git` metadata ({a!r}). Ask the owner if manual Git cleanup is needed."

        if prog in ("find", "gfind") and "-delete" in args:
            if any(is_dot_git_target(a) for a in args):
                return "Blocked `find ... -delete` targeting `.git` metadata."

        if prog == "git":
            hit = check_git_tokens(args)
            if hit:
                return hit
            # Skip message arguments (-m / --message) when checking for .env reads
            if "check-ignore" in args or "status" in args:
                continue

        # Secret .env read protection (ignore benign naming commands and -m/--exclude values)
        if prog not in SAFE_PATH_VERBS:
            skip_next = False
            for idx, a in enumerate(args):
                if skip_next:
                    skip_next = False
                    continue
                if prog == "git" and "commit" in args and a.startswith(("-am", "-m")):
                    skip_next = a in ("-am", "-m")
                    continue
                if a in ("-m", "--message", "--exclude", "--iglob", "-g", "--glob"):
                    skip_next = True
                    continue
                if a.startswith(("--message=", "--exclude=", "--glob=", "--iglob=")):
                    continue
                # Allow `cp .env.example .env` when creating local .env from a safe template
                if prog == "cp" and idx == len(args) - 1 and len(args) >= 2:
                    src = args[-2]
                    if Path(src).name.lower().startswith(".env.") and not is_secret_env_token(src, safe_suffixes):
                        continue
                if is_secret_env_token(a, safe_suffixes):
                    return (
                        f"Blocked reading/modifying secret file {a!r}. "
                        "Inspect `.env.example` instead or ask the owner."
                    )
    return None


def read_language_summary():
    path = Path(os.environ.get("AGENT_LANGUAGE_FILE") or (Path.home() / ".config" / "agent-harness" / "language"))
    if not path.is_file():
        return None
    vals = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.split("#", 1)[0].strip()
    if not vals.get("reply"):
        return None
    parts = [f"reply={vals['reply']}"]
    if vals.get("notes"):
        parts.append(f"notes={vals['notes']}")
    if vals.get("steps"):
        parts.append(f"steps={vals['steps']}")
    return ", ".join(parts)


def read_progress_slice(root, max_chars=2400):
    prog = root / "PROGRESS.md"
    if not prog.is_file() or redirected(prog):
        return None
    lines = prog.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    sections = 0
    total = 0
    for line in lines:
        if line.startswith("## "):
            sections += 1
            if sections > 2:
                out.append("  ... (read remaining PROGRESS.md sections selectively with rg)")
                break
        if total + len(line) + 1 > max_chars:
            out.append("  ... (truncated; read PROGRESS.md by section)")
            break
        out.append(line)
        total += len(line) + 1
    return "\n".join(out).strip() or None


def build_session_start(root):
    if not root:
        return ""
    lines = [
        "Agent Harness: read global skill `agent-harness` for procedures; direct specialists: "
        "`ah-reviewer`, `ah-plan-critic`, `ah-security-reviewer`."
    ]
    branch = git_out(root, "branch", "--show-current") or git_out(root, "rev-parse", "--short", "HEAD") or "unborn"
    lines.append(f"Branch: {branch}")

    log = git_out(root, "log", "--oneline", "-3")
    if log:
        lines.append("Recent commits:\n" + "\n".join("  " + l for l in log.splitlines()))

    status = git_out(root, "status", "--short")
    if status:
        s_lines = status.splitlines()
        shown = "\n".join("  " + l for l in s_lines[:8])
        more = f"\n  ... (+{len(s_lines) - 8} more)" if len(s_lines) > 8 else ""
        lines.append(f"Uncommitted ({len(s_lines)} files — treat pre-existing edits as owner's):\n{shown}{more}")

    lang = read_language_summary()
    if lang:
        lines.append(f"Language (~/.config/agent-harness/language): {lang}")

    prog = read_progress_slice(root)
    if prog:
        lines.append(f"PROGRESS.md (top slice):\n{prog}")

    return "\n".join(lines)


def emit_session_start(client, text):
    if client == "antigravity":
        payload = {"injectSteps": [{"systemMessage": {"systemMessage": text}}]} if text else {}
        print(json.dumps(payload, ensure_ascii=False))
    elif text:
        print(text)


def emit_pre_command(client, denial_reason):
    if client == "antigravity":
        payload = {"decision": "deny", "reason": denial_reason} if denial_reason else {"decision": "allow"}
        print(json.dumps(payload, ensure_ascii=False))
    elif denial_reason:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"Agent Harness guard: {denial_reason}",
            }
        }, ensure_ascii=False))


def main():
    if os.name == "nt":
        # Hook protocols carry UTF-8 JSON, even when Python -I ignores PYTHONUTF8.
        sys.stdin.reconfigure(encoding="utf-8-sig")
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3 or sys.argv[1] not in CLIENTS or sys.argv[2] not in EVENTS:
        sys.exit(f"Usage: {sys.argv[0]} <{'|'.join(CLIENTS)}> <{'|'.join(EVENTS)}>")
    client, event = sys.argv[1], sys.argv[2]
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        data = {}

    if os.environ.get("SECOND_OPINION_RUN") and event == "session-start":
        emit_session_start(client, "")
        return

    root = find_repo_root(data, client)
    if event == "session-start":
        emit_session_start(client, build_session_start(root))
        return

    if client == "antigravity":
        cmd = (((data.get("toolCall") or {}).get("args") or {}).get("CommandLine")) or ""
    else:
        cmd = ((data.get("tool_input") or {}).get("command")) or ""

    reason = check_command(cmd, load_not_secrets(root))
    emit_pre_command(client, reason)


if __name__ == "__main__":
    main()

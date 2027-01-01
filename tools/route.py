"""One-shot advice for the coordinator. No sessions, shell commands or network."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
from links import redirected

TIERS = ("light", "standard", "deep")
WORKERS = {
    "claude": ("sonnet", "sonnet", "opus"),
    "codex": ("gpt-6-luna high", "gpt-6.2-sol medium", "gpt-6.3-astra high"),
    "agy": ("gemini-4-neon-low", "gemini-4-neon-medium", "gemini-4-neon-high"),
}
FEATURES = ("idea_attack", "plan_attack", "outside", "second_opinion", "acceptance", "docs_sync")


def fingerprint():
    root = Path(__file__).resolve().parents[1]
    result = hashlib.sha256()
    for pattern in ("VERSION", "bin/ah*", "entry/*.md", "core/**/*.md", "core/**/*.py", "core/**/*.m",
                    "tools/*.py", "specialists/*/ROLE.md"):
        for path in sorted(root.glob(pattern), key=lambda p: p.as_posix()):
            result.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return result.hexdigest()[:16]


def features(path):
    result = {}
    if redirected(path.parent) or redirected(path):
        print("Ignoring linked project feature settings.", file=sys.stderr)
        return result
    if path.is_file():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = line.partition("#")[0].strip()
            if not line:
                continue
            match = re.fullmatch(r"""(\w+)\s*=\s*(["'])(auto|manual|off)\2""", line)
            if not match or match[1] not in FEATURES or match[1] in result:
                print(f"Review {path}:{number} (invalid or duplicate setting)", file=sys.stderr)
                if line.partition("=")[0].strip() in FEATURES:
                    result[line.partition("=")[0].strip()] = "manual"
                continue
            result[match[1]] = match[3]
    return result


def worker_model(client, tier, home):
    """Resolve a canonical client's model without inspecting the project."""
    model = WORKERS[client][TIERS.index(tier)]
    overrides = home / ".config/agent-harness/models.json"
    source = "default"
    if overrides.is_file():
        cfg = json.loads(overrides.read_text(encoding="utf-8"))
        if isinstance(cfg, dict) and "antigravity" in cfg:
            if "agy" in cfg:
                raise ValueError("use only one of agy or antigravity")
            cfg["agy"] = cfg.pop("antigravity")
        if not isinstance(cfg, dict) or any(k not in WORKERS or not isinstance(v, dict)
                                            or set(v).difference(TIERS) for k, v in cfg.items()):
            raise ValueError("expected claude/codex/agy and light/standard/deep")
        if tier in cfg.get(client, {}):
            source = "models.json"
            model = cfg[client][tier]
    if not isinstance(model, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/-]*( (low|medium|high|xhigh|max|ultra))?", model):
        raise ValueError("invalid worker model")
    name, _, effort = model.partition(" ")
    if effort and client != "codex":
        raise ValueError("only codex accepts a separate effort")
    return name, effort or None, source


def route(client, tier, root, home):
    client = "agy" if client == "antigravity" else client
    name, effort, source = worker_model(client, tier, home)
    settings = features(root / ".harness/features.toml")
    enabled = settings.get("plan_attack") != "off"
    return dict(fingerprint=fingerprint(), client=client, tier=tier, worker=name, source=source, effort=effort,
                features=settings, plan_critics=0 if not enabled or tier == "light" else (4 if tier == "deep" else 1),
                judge=enabled and tier == "deep")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=(*WORKERS, "antigravity"))
    parser.add_argument("tier", choices=TIERS, nargs="?", default="standard")
    args = parser.parse_args()
    try:
        print(json.dumps(route(args.client, args.tier, Path.cwd(), Path.home())))
    except (AttributeError, ValueError, OSError) as exc:
        parser.error(str(exc))

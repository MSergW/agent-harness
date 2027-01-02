"""Agent Harness
  ah ask <codex|claude|agy> "question" [--transport cli|api] [--files ...]
  ah review <provider> [--base main] [--files path ...] [--context file ...] [--transport cli|api] [--full-project]
  ah plan-review <provider> PLAN [--files path ...] [--context file ...] [--transport cli|api] [--full-project]
      [--model ID [--goal FILE] [--brief FILE|-] [--no-cards] [--effort LEVEL]]
  Reviews omit the checkout by default. CLI --full-project requires separate checkout approval.
  ah cards <role> [query] [--tags a,b] [--compact]    # 1-shot methodology + matching memory cards
  ah hit <role> <card_id> [--note ...]    # record a card hit
  ah memory <index|search|show|audit> ... # inspect specialist memory
  ah install [--clients ...]    # link global skill & generate native ah-* profiles
  ah update [latest|X.Y.Z] [--dry-run]    # update the managed installation
  ah route <claude|codex|agy> [light|standard|deep] # worker and project preferences
  ah notice claude [--plan FILE] [--panel] [--language en|ru] [--timeout SECONDS]
  ah notice claude --plan FILE --preview    # print private Agent calls including prompts
  ah notice claude --plan FILE --arm-project [--timeout SECONDS]  # private calls for project windows
  ah notice claude --plan FILE --prepare-step ID --owner-approved --outside STATE --plan-attack STATE --second-opinion STATE
  ah notice claude --finish-batch TOKEN --results-checked
  ah notice claude --clear-project    # remove project assignments
  ah notice pr [--panel] [--language en|ru]    # emit a checked PR declaration from stdin
  ah pr open --plan PLAN --title TEXT --body-file FILE --reviewed BASE HEAD
      --check PASS|PASS_WITH_GAPS [--gap TEXT] [--base main] [--panel]    # push, compare, announce, open
  ah report PLAN [--final] [--base REV]    # create or refresh the local run report
  ah language    # show configured language preferences as JSON
  ah --version
  ah hooks --clients claude [--coordinate | --notices | --no-notices] --write DIR  # project attempt windows on macOS
  ah hooks [--clients ...] [--start-only] [--write DIR]  # print or install minimal SessionStart + shell guard
"""
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = {
    "ask": ("ask",),
    "review": ("ask", "--review"),
    "plan-review": ("ask", "--plan-review"),
    "memory": ("memory",),
    "cards": ("memory", "bundle"),
    "bundle": ("memory", "bundle"),
    "hit": ("memory", "hit"),
    "audit": ("memory", "audit"),
    "install": ("install", "global"),
    "hooks": ("install", "hooks"),
    "route": ("route",),
    "language": ("language",),
    "notice": ("notice",),
    "report": ("run_report",),
    "pr": ("pr",),
}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    managed = ROOT == Path.home().resolve() / ".local/share/agent-harness"
    if cmd in ("help", "--help", "-h"):
        print(__doc__, end="")
    elif cmd == "--version":
        print("Agent Harness", (ROOT / "VERSION").read_text(encoding="ascii").strip())
    elif cmd == "update" or (cmd == "install" and managed):
        if not managed:
            sys.exit("ah update requires the managed installation")
        # Snapshot all updater code before switching the checkout, including
        # for a rollback to a version that predates this command.
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "bootstrap.pyz"
            runpy.run_path(str(ROOT / "tools/bootstrap_bundle.py"))["build"](bundle)
            sys.argv[1] = "add" if cmd == "install" else "update"
            runpy.run_path(str(bundle), run_name="__main__")
    elif cmd in COMMANDS:
        script, *prefix = COMMANDS[cmd]
        folder = ROOT / "tools" if script == "route" else ROOT / "core/scripts"
        path = str(folder / (script + ".py"))
        sys.argv = [path, *prefix, *sys.argv[2:]]
        runpy.run_path(path, run_name="__main__")
    else:
        print(f"Unknown command: {cmd} (try: ah --help)", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()

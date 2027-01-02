"""Create or refresh the local report of one plan run.

The facts block comes from Git and recorded external attempts. The coordinator writes everything below it.
"""
import argparse
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory
from executables import git_command
from language import read_language
from platform_io import private_directory, private_temp

LOG = "external-attempts.jsonl"
END = "<!-- facts end: write below this line -->"
HEADER = re.compile(r"<!-- harness-report status=(?:draft|final) started=(\S+) saved=\S+ base=([0-9a-f]+) -->\n")
SECTIONS = {
    "en": ("Run report", (
        "Conditions: client, models, steps and their tiers",
        "Numbers: time, review rounds, full checks, stops for the owner",
        "Each BLOCK: cause, fix, recheck. Was the rule missing, ignored, insufficient, or the finding false?",
        "Obstacles by cost. Separate harness, project and client",
        "Earlier obstacles: repeated, gone, or not exercised",
        "Rules that caught a real error and rules that only took time",
        "Not checked",
        "Up to three proposals: problem, evidence, change, how the next run shows that it helped")),
    "ru": ("Отчёт о прогоне", (
        "Условия: клиент, модели, шаги и их уровни",
        "Цифры: время, раунды ревью, полные проверки, остановки на владельца",
        "Каждый BLOCK: причина, исправление, перепроверка. Правила не было, его не выполнили, оно не помогло или замечание ложное?",
        "Помехи по убыванию цены. Отдельно harness, проект и клиент",
        "Прошлые помехи: повторились, исчезли или ситуация не возникла",
        "Какие правила поймали реальную ошибку, а какие только отняли время",
        "Что не проверено",
        "До трёх предложений: проблема, доказательство, правка, как следующий прогон покажет пользу")),
}


def git(*args):
    result = subprocess.run([git_command(), "--no-optional-locks", *args], capture_output=True)
    if result.returncode:
        raise ValueError("git failed: " + result.stderr.decode(errors="replace").strip()[:200])
    return result.stdout.decode(errors="replace").strip()


def project():
    """Name one project identically from each of its worktrees."""
    common = Path(git("rev-parse", "--git-common-dir")).resolve()
    name = common.parent.name if common.name == ".git" else common.stem
    return f"{name}-{hashlib.sha256(str(common).encode()).hexdigest()[:6]}"


def branch():
    return git("branch", "--show-current") or "detached"


def record_attempt(provider, purpose, started, seconds, limit, outcome):
    """Log an external call without its question or answer."""
    try:
        where = dict(project=project(), branch=branch())
    except (ValueError, OSError):
        where = dict(project=None, branch=None)
    memory._append_jsonl(LOG, dict(where, ts=started, provider=provider, purpose=purpose,
                                   seconds=round(seconds), limit=limit, outcome=outcome), optional=True)


def facts(plan, base, started):
    name, current = project(), branch()
    version = (Path(__file__).resolve().parents[2] / "VERSION").read_text(encoding="ascii").strip()
    commits = git("log", "--reverse", "--format=- %h %s", f"{base}..HEAD")
    attempts = [f"- {row['ts']} {row['provider']} {row['purpose']}: {row['outcome']}, "
                f"{row['seconds']} s of {row['limit']} s"
                for row in memory._read_jsonl(LOG)
                if row["project"] == name and row["branch"] == current and row["ts"] >= started]
    return "\n".join([
        f"- Project: {name}", f"- Plan: {plan}", f"- Branch: {current}", f"- Agent Harness: {version}",
        f"- Base: {base[:12]}, head: {git('rev-parse', '--short=12', 'HEAD')}",
        "", "Commits:", commits or "- none", "", "External attempts:", "\n".join(attempts) or "- none recorded", ""])


def refresh(plan, *, final=False, base=None, late_base=None):
    """Return the report path and text. Keep everything the coordinator wrote.

    late_base applies only when no report exists yet. That report then stays a draft.
    """
    root = Path(git("rev-parse", "--show-toplevel")).resolve()
    plan = Path(plan).resolve()
    if not plan.is_file():
        raise ValueError(f"plan not found: {plan}")
    path = Path.home() / ".agent-harness/run-reports" / f"{project()}--{plan.stem}.md"
    now = memory._now()
    if path.is_file():
        old = path.read_text(encoding="utf-8")
        header = HEADER.match(old)
        if not header or END not in old:
            raise ValueError(f"report header or facts marker is missing, restore it or move the file: {path}")
        started, saved_base = header.groups()
        notes = old.split(END, 1)[1]
    else:
        started, saved_base = now, git("rev-parse", "HEAD")
        if late_base:
            base, final = base or late_base, False
        if base:
            # A report created late shows the attempts made since its base.
            seconds = int(git("show", "-s", "--format=%ct", "--end-of-options", base + "^{commit}"))
            started = dt.datetime.fromtimestamp(seconds, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        language = "ru" if read_language().get("reply", "").lower()[:2] in ("ru", "ру") else "en"
        title, questions = SECTIONS[language]
        notes = f"\n\n# {title}: {plan.stem}\n" + "".join(
            f"\n## {number}. {question}\n" for number, question in enumerate(questions, 1))
    if base:
        saved_base = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
    shown = plan.relative_to(root).as_posix() if root in plan.parents else plan.name
    text = (f"<!-- harness-report status={'final' if final else 'draft'} started={started} "
            f"saved={now} base={saved_base} -->\n\n{facts(shown, saved_base, started)}{END}{notes}")
    return path, text


def save(path, text):
    private_directory(path.parent)
    with private_temp(path.parent) as tmp:
        tmp.write(text)
    os.replace(tmp.name, path)


def main():
    parser = argparse.ArgumentParser(prog="ah report", description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", help="plan file of this run")
    parser.add_argument("--final", action="store_true", help="mark the run as finished")
    parser.add_argument("--base", help="commit the run started from, if the report is created late (default HEAD)")
    args = parser.parse_args()
    path, text = refresh(args.plan, final=args.final, base=args.base)
    try:
        save(path, text)
    except (OSError, ValueError) as exc:
        print(text)
        sys.exit(f"ah report: not saved ({exc}). In a sandbox, request approval and repeat this command. "
                 "Otherwise show the report in chat and continue.")
    print(path)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"ah report: {exc}")

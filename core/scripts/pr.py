"""Push the reviewed commit, compare it on the remote, announce and open one new PR."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_report
from executables import git_command, windows_directories
from language import read_language
from notice_pr import parse_pr, render_pr


def gh_command():
    if os.name != "nt":
        return ["gh"]
    path = shutil.which("gh.exe", path=os.pathsep.join(map(str, windows_directories())))
    if not path:
        raise ValueError("gh.exe missing from PATH")
    return [path]


def run(command, action):
    """Run without a shell, so that no argument is ever reinterpreted."""
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, env=env)
    if result.returncode:
        raise ValueError(f"{action} failed: " + result.stderr.decode(errors="replace").strip()[:1000])
    return result.stdout.decode(errors="replace").strip()


def remote_tips(remote, *branches):
    refs = [f"refs/heads/{name}" for name in branches]
    lines = run([git_command(), "ls-remote", "--refs", remote, *refs], "reading the remote").splitlines()
    tips = dict(reversed(line.split("\t", 1)) for line in lines)
    return [tips.get(ref) for ref in refs]


def notify(item, panel):
    reply = read_language()
    language = "ru" if (reply.get("notes") or reply.get("reply", "")).lower()[:2] in ("ru", "ру") else "en"
    if panel:
        from notice import report_pr
        if report_pr(json.dumps(item).encode(), language, True):
            raise ValueError("the notice was not confirmed, no PR created")
    else:
        print(render_pr(item, language), flush=True)


def open_pr(args):
    body = Path(args.body_file).resolve()
    if not body.is_file():
        raise ValueError(f"body file not found: {body}")
    if not Path(args.plan).is_file():
        raise ValueError(f"plan not found: {Path(args.plan).resolve()}")
    head, branch = run_report.git("rev-parse", "HEAD"), run_report.git("branch", "--show-current")
    if not branch or branch == args.base:
        raise ValueError("switch to the task branch first")
    base, _ = remote_tips(args.remote, args.base, branch)
    if not base:
        raise ValueError(f"{args.base} not found on {args.remote}")
    reviewed = [run_report.git("rev-parse", "--verify", "--end-of-options", rev + "^{commit}")
                for rev in args.reviewed]
    if reviewed != [base, head]:
        raise ValueError(f"the review covers {reviewed[0][:12]}..{reviewed[1][:12]}, "
                         f"this PR is {base[:12]}..{head[:12]}")
    files = run_report.git("-c", "core.quotePath=false", "diff", "--name-only", "--no-renames",
                           f"{base}...{head}").splitlines()
    scope = dict(base=base, head=head)
    item = parse_pr(json.dumps(dict(
        scope, action="open", simulation=False, pr=None, remote_base=base, remote_head=head, files=files,
        review=dict(scope, result="OK"), checks=[dict(scope, result=args.check)], gaps=args.gap)).encode())

    run([git_command(), "push", "--no-follow-tags", args.remote, f"{head}:refs/heads/{branch}"], "push")
    if remote_tips(args.remote, args.base, branch) != [base, head]:
        raise ValueError("remote commits differ from the reviewed ones, no PR created")
    notify(item, args.panel)
    url = run([*gh_command(), "pr", "create", "--base", args.base, "--head", branch, "--title", args.title,
               "--body-file", str(body)], "creating the PR").splitlines()[-1]
    print(url, flush=True)
    actual = json.loads(run([*gh_command(), "pr", "view", url, "--json", "headRefOid,baseRefName"],
                            f"PR {url} is open, but reading it back"))
    if actual != dict(headRefOid=head, baseRefName=args.base):
        raise ValueError(f"PR {url} is open with an unexpected head or base: {actual}")
    try:
        path, text = run_report.refresh(args.plan, final=True, late_base=base)
        run_report.save(path, text)
        print(path)
        if "status=draft" in text.split("\n", 1)[0]:
            print("ah pr: the run report did not exist and is a draft. Fill it in and close it with "
                  "ah report PLAN --final", file=sys.stderr)
    except (OSError, ValueError) as exc:
        print(f"ah pr: the PR is open, the run report was not saved ({exc})", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(prog="ah pr", description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=["open"])
    parser.add_argument("--plan", required=True, help="plan whose run report is finished with this PR")
    parser.add_argument("--title", required=True)
    parser.add_argument("--body-file", required=True)
    parser.add_argument("--reviewed", required=True, nargs=2, metavar=("BASE", "HEAD"),
                        help="commits covered by the reviewer's OK")
    parser.add_argument("--check", required=True, choices=["PASS", "PASS_WITH_GAPS"],
                        help="latest project check on the reviewed commit")
    parser.add_argument("--gap", action="append", default=[], help="one gap of that check, repeat as needed")
    parser.add_argument("--base", default="main", help="target branch (default main)")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--panel", action="store_true", help="also show the macOS notice window")
    open_pr(parser.parse_args())


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"ah pr: {exc}")

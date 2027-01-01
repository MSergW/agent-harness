"""Verify manual Test evidence for a new version tag or the first dispatch on main."""
from datetime import datetime
import json
import os
import re
import subprocess
from typing import NamedTuple, Optional

MATRIX = {
    "offline (ubuntu-latest, 3.13)": "ubuntu-latest",
    "offline (macos-latest, 3.13)": "macos-latest",
    "offline (windows-latest, 3.13)": "windows-latest",
    "offline (ubuntu-24.04, 3.9)": "ubuntu-24.04",
}
RELEASE = "Publish GitHub release"


class Evidence(NamedTuple):
    run_id: int
    attempt: int
    sha: str
    tree: Optional[str]


class Miss(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Miss(reason)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path], timeout=20))


def successful(item):
    return item["status"] == "completed" and item["conclusion"] == "success"


def passed_steps(job, required):
    steps = [s for s in job["steps"] if s["name"] in required]
    return (len(steps) == len(required) and {s["name"] for s in steps} == required
            and all(map(successful, steps)))


def full_matrix(jobs):
    remaining = MATRIX.copy()
    for name, job in jobs.items():
        if name == "reuse" and job["conclusion"] in ("skipped", "success"):
            continue
        if name == RELEASE and job["conclusion"] == "skipped":
            continue
        runner = remaining.pop(name, None)
        if not runner or not successful(job) or job["labels"] != [runner]:
            return False
        required = {"Bash launcher (Git Bash on Windows)", "Offline suite"}
        if runner == "windows-latest":
            required.update(("Windows PowerShell 5.1", "PowerShell 7"))
        if not passed_steps(job, required):
            return False
    return not remaining


def reused_matrix(jobs):
    # A failed continue-on-error lookup can still produce a successful job.
    return (jobs.keys() == {"offline", "reuse", RELEASE}
            and jobs["offline"]["conclusion"] == jobs[RELEASE]["conclusion"] == "skipped"
            and jobs["offline"]["steps"] == [] and successful(jobs["reuse"])
            and passed_steps(jobs["reuse"], {"Verified manual matrix"}))


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def branch_run(run):
    branch = run["head_branch"]
    return isinstance(branch, str) and branch and run["display_title"] == f"Test refs/heads/{branch}"


def positive(value):
    return type(value) is int and value > 0


def valid_sha(value):
    return re.fullmatch("[0-9a-f]{40}", value)


def merge_parent(repo, sha):
    commit = api(f"repos/{repo}/git/commits/{sha}")
    parents = [p["sha"] for p in commit["parents"]]
    require(commit["sha"] == sha and len(parents) == 2 and all(map(valid_sha, parents))
            and len({sha, *parents}) == 3, "Target is not a two-parent merge.")
    parent = api(f"repos/{repo}/git/commits/{parents[1]}")
    tree = commit["tree"]["sha"]
    require(parent["sha"] == parents[1] and valid_sha(tree) and parent["tree"]["sha"] == tree,
            "The PR and merge trees do not match.")
    return parents[1], tree


def first_main(main, runs):
    # Status can change while the current run is in progress. Its identity cannot.
    require(len(runs) == 1 and main["run_attempt"] == 1
            and main["head_branch"] == "main" and branch_run(main)
            and all(runs[0][key] == main[key] for key in
                    ("id", "run_attempt", "run_number", "created_at", "head_branch", "display_title")),
            "Not the first manual attempt on main.")


def verify(repo, sha, run_id, event):
    base = f"repos/{repo}/actions"
    require(valid_sha(sha) and positive(run_id) and event in ("push", "workflow_dispatch"),
            "Unexpected target.")
    target = api(f"{base}/runs/{run_id}")
    workflow = target["workflow_id"]

    def matches(run, commit, trigger):
        return (run["event"] == trigger and run["head_sha"] == commit
                and run["workflow_id"] == workflow and run["path"] == ".github/workflows/test.yml"
                and run["repository"]["full_name"] == repo
                and run["head_repository"]["full_name"] == repo
                and all(positive(run[k]) for k in ("id", "run_number", "run_attempt")))

    require(positive(workflow) and target["id"] == run_id and matches(target, sha, event),
            "Target workflow does not match.")

    def history(commit):
        path = f"{base}/workflows/{workflow}/runs?event=workflow_dispatch&head_sha={commit}&per_page=100"
        data = api(path)
        runs = data["workflow_runs"]
        require(positive(data["total_count"]) and len(runs) == data["total_count"] <= 100
                and all(matches(r, commit, "workflow_dispatch") for r in runs)
                and len({r["id"] for r in runs}) == len({r["run_number"] for r in runs}) == len(runs),
                "Missing, incomplete or ambiguous manual history.")
        return runs

    def latest(runs, before):
        # A retry of an older run does not change its run number.
        run = max(runs, key=lambda r: r["run_number"])
        started = timestamp(run["created_at"])
        require(successful(run) and run["run_number"] < before["run_number"]
                and run["id"] not in (run_id, before["id"])
                and started <= timestamp(run["updated_at"]) < timestamp(before["created_at"])
                and all(r is run or (r["status"] == "completed" and timestamp(r["updated_at"]) < started)
                        for r in runs), "Manual run is stale, overlapping or unsuccessful.")
        source, attempt = run["id"], run["run_attempt"]
        data = api(f"{base}/runs/{source}/attempts/{attempt}/jobs?per_page=100")
        jobs = {job["name"]: job for job in data["jobs"]}
        require(len(jobs) == len(data["jobs"]) == data["total_count"]
                and all(j["run_id"] == source and j["run_attempt"] == attempt
                        and j["head_sha"] == run["head_sha"] and j["status"] == "completed"
                        for j in jobs.values()), "Incomplete or mixed manual jobs.")
        return run, jobs

    runs = history(sha)
    if event == "push":
        main, jobs = latest(runs, target)
        if full_matrix(jobs):
            require(history(sha) == runs, "Manual history changed during lookup.")
            return Evidence(main["id"], main["run_attempt"], sha, None)
        require(reused_matrix(jobs), "No complete matrix or verified reuse on main.")
    else:
        main = target
    first_main(main, runs)
    parent, tree = merge_parent(repo, sha)
    pr_runs = history(parent)
    pr, jobs = latest(pr_runs, main)
    require(branch_run(pr) and full_matrix(jobs), "No complete branch matrix on the second parent.")
    require(history(parent) == pr_runs, "PR history changed during lookup.")
    if event == "push":
        require(history(sha) == runs, "Manual history changed during lookup.")
    else:
        first_main(main, history(sha))
    return Evidence(pr["id"], pr["run_attempt"], parent, tree)


def source_run(repo, sha, run_id, event="push"):
    try:
        return verify(repo, sha, run_id, event)
    except Miss as error:
        print(error)
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"Manual test lookup unavailable ({type(error).__name__}).")
    return None


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    sha = os.environ["GITHUB_SHA"]
    source = source_run(repo, sha, int(os.environ["GITHUB_RUN_ID"]), os.environ["GITHUB_EVENT_NAME"])
    if source is None:
        print("No verified manual run. Running the full test matrix.")
        return
    url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/actions/runs/{source.run_id}/attempts/{source.attempt}"
    message = (f"Reused four jobs from [manual run {source.run_id}, attempt {source.attempt}]({url}) "
               f"at `{source.sha}` for `{sha}`.")
    if source.tree:
        message += f" Shared tree `{source.tree}`."
    print(message)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        print(message, file=summary)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print("verified=true", file=output)


if __name__ == "__main__":
    main()

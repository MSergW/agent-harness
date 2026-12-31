"""Find a completed manual Test matrix for a newly created version tag."""
from datetime import datetime
import json
import os
import re
import subprocess

MATRIX = {
    "offline (ubuntu-latest, 3.13)": "ubuntu-latest",
    "offline (macos-latest, 3.13)": "macos-latest",
    "offline (windows-latest, 3.13)": "windows-latest",
    "offline (ubuntu-24.04, 3.9)": "ubuntu-24.04",
}


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path], timeout=20))


def successful(item):
    return item["status"] == "completed" and item["conclusion"] == "success"


def full_matrix(data, run_id, attempt, sha):
    if len(data["jobs"]) != data["total_count"]:
        return False
    remaining = MATRIX.copy()
    for job in data["jobs"]:
        if (job["run_id"] != run_id or job["run_attempt"] != attempt
                or job["head_sha"] != sha or job["status"] != "completed"):
            return False
        if job["name"] in ("reuse", "Publish GitHub release") and job["conclusion"] == "skipped":
            continue
        runner = remaining.pop(job["name"], None)
        if not runner or not successful(job) or job["labels"] != [runner]:
            return False
        required = {"Bash launcher (Git Bash on Windows)", "Offline suite"}
        if runner == "windows-latest":
            required.update(("Windows PowerShell 5.1", "PowerShell 7"))
        steps = [s for s in job["steps"] if s["name"] in required]
        if (len(steps) != len(required) or {s["name"] for s in steps} != required
                or not all(map(successful, steps))):
            return False
    return not remaining


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def source_run(repo, sha, run_id):
    """Return a run ID only for complete, unambiguous evidence. Never filter by success."""
    base = f"repos/{repo}/actions"

    def matches(run, event):
        return (run["event"] == event and run["head_sha"] == sha
                and run["path"] == ".github/workflows/test.yml"
                and run["repository"]["full_name"] == repo
                and run["head_repository"]["full_name"] == repo)

    try:
        if not re.fullmatch("[0-9a-f]{40}", sha):
            return None
        tag = api(f"{base}/runs/{run_id}")
        if tag["id"] != run_id or not matches(tag, "push"):
            return None
        workflow = tag["workflow_id"]
        if type(workflow) is not int or workflow <= 0:
            return None
        # A newer failed or unfinished dispatch invalidates an older success.
        path = f"{base}/workflows/{workflow}/runs?event=workflow_dispatch&head_sha={sha}&per_page=1"
        run, = api(path)["workflow_runs"]
        source, attempt = run["id"], run["run_attempt"]
        if (not matches(run, "workflow_dispatch") or run["workflow_id"] != workflow
                or not successful(run) or type(source) is not int or source <= 0 or source == run_id
                or type(attempt) is not int or attempt <= 0
                or run["run_number"] >= tag["run_number"]
                or timestamp(run["updated_at"]) >= timestamp(tag["created_at"])):
            return None
        data = api(f"{base}/runs/{source}/attempts/{attempt}/jobs?per_page=100")
        # A new dispatch or rerun could have started while fetching its jobs.
        if full_matrix(data, source, attempt, sha) and api(path)["workflow_runs"] == [run]:
            return source
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"Manual test lookup unavailable ({type(error).__name__}).")
    return None


if __name__ == "__main__":
    repo = os.environ["GITHUB_REPOSITORY"]
    sha = os.environ["GITHUB_SHA"]
    source = source_run(repo, sha, int(os.environ["GITHUB_RUN_ID"]))
    if source is None:
        print("No verified manual run. Running the full test matrix.")
    else:
        url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/actions/runs/{source}"
        print(f"Reusing manual tests for {sha} from {url}")
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            print(f"Reused [manual test run {source}]({url}) for `{sha}`.", file=summary)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print("verified=true", file=output)

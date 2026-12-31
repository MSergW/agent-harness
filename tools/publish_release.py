"""Publish an already tested version tag from GitHub Actions."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from release_notes import release_notes


def version(tag):
    if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        return tuple(map(int, tag[1:].split(".")))
    return ()


def publish(env):
    ref = env["GITHUB_REF"]
    tag = ref.removeprefix("refs/tags/")
    if env["GITHUB_EVENT_NAME"] != "push" or tag == ref or not version(tag):
        raise ValueError("publication requires a version tag push")

    repo = env["GITHUB_REPOSITORY"]
    sha = env["GITHUB_SHA"]
    notes = release_notes(tag, ROOT, repo)
    pages = json.loads(subprocess.check_output([
        "gh", "api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100",
    ]))
    newer = False
    for page in pages:
        for release in page:
            existing = release["tag_name"]
            if existing == tag:
                if release["draft"] or release["prerelease"]:
                    raise ValueError(f"{tag} already has a draft or prerelease. Review it manually.")
                print(f"{tag} is already published. Leaving it unchanged.")
                return
            if not release["draft"] and not release["prerelease"] and version(existing) > version(tag):
                newer = True

    # Resolve annotated tags to their underlying commit immediately before creation.
    remote = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/commits/{ref}"]))
    if remote["sha"] != sha:
        raise ValueError("tag no longer points at the tested commit")

    command = ["gh", "release", "create", tag, "--repo", repo, "--verify-tag",
               "--title", f"Agent Harness {tag[1:]}", "--notes-file", "-"]
    if newer:
        command.append("--latest=false")
    subprocess.run(command, input=notes, encoding="utf-8", check=True)


if __name__ == "__main__":
    try:
        publish(os.environ)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Release failed: {error}")

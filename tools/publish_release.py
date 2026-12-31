"""Publish an already tested version tag from GitHub Actions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "core" / "scripts"))
from bootstrap_bundle import build
from release_notes import release_notes
from releases import COMMIT, MARKER, VERSION, ReleaseError, published_commit


def version(tag):
    if tag.startswith("v") and VERSION.fullmatch(tag[1:]):
        return tuple(map(int, tag[1:].split(".")))
    return ()


def publish(env):
    ref = env["GITHUB_REF"]
    tag = ref.removeprefix("refs/tags/")
    if env["GITHUB_EVENT_NAME"] != "push" or tag == ref or not version(tag):
        raise ValueError("publication requires a version tag push")

    repo = env["GITHUB_REPOSITORY"]
    sha = env["GITHUB_SHA"]
    if not COMMIT.fullmatch(sha):
        raise ValueError("publication requires a full tested commit SHA")
    notes = release_notes(tag, ROOT, repo)
    if MARKER in notes:
        raise ValueError("release notes already contain a tested commit marker")
    pages = json.loads(subprocess.check_output([
        "gh", "api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100",
    ]))
    newer = False
    published = None
    for page in pages:
        for release in page:
            existing = release["tag_name"]
            if existing == tag:
                if release["draft"] or release["prerelease"]:
                    raise ValueError(f"{tag} already has a draft or prerelease. Review it manually.")
                published = release
            if not release["draft"] and not release["prerelease"] and version(existing) > version(tag):
                newer = True

    # Resolve annotated tags to their underlying commit immediately before creation.
    remote = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/commits/{ref}"]))
    if remote["sha"] != sha:
        raise ValueError("tag no longer points at the tested commit")

    with tempfile.TemporaryDirectory() as directory:
        archive = Path(directory) / "ah-bootstrap.pyz"
        build(archive)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if published is not None:
            if published_commit(published.get("body")) != sha:
                raise ValueError(f"{tag} was published with a different tested commit")
            assets = [asset for asset in published.get("assets", []) if asset["name"] == "ah-bootstrap.pyz"]
            label = "`ah-bootstrap.pyz` SHA-256 "
            checksums = [line for line in published["body"].splitlines() if line.startswith(label)]
            if (len(assets) != 1 or assets[0].get("state") != "uploaded"
                    or checksums != [f"{label}`{digest}`"]
                    or assets[0].get("digest") != f"sha256:{digest}"):
                raise ValueError(f"{tag} bootstrap archive or checksum missing or changed. Review it manually.")
            print(f"{tag} is already published. Leaving it unchanged.")
            return

        command = ["gh", "release", "create", tag, "--repo", repo, "--verify-tag",
                   "--title", f"Agent Harness {tag[1:]}", "--notes-file", "-"]
        if newer:
            command.append("--latest=false")
        body = f"{notes}\n\n<!-- {MARKER} {sha} -->"
        body += f"\n\n`{archive.name}` SHA-256 `{digest}`"
        subprocess.run([*command, str(archive)], input=body, encoding="utf-8", check=True)


if __name__ == "__main__":
    try:
        publish(os.environ)
    except (ReleaseError, ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Release failed: {error}")

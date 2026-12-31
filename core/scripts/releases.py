"""Resolve the official stable release or an explicitly pinned Git tag."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

if __package__:
    from .executables import git_command
else:
    from executables import git_command


URL = "https://github.com/MSergW/agent-harness.git"
LATEST_URL = "https://api.github.com/repos/MSergW/agent-harness/releases/latest"
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
COMMIT = re.compile(r"[0-9a-f]{40}")
MARKER = "agent-harness-tested-commit:"


class ReleaseError(RuntimeError):
    """Release selection or validation failed."""


def published_commit(body: object) -> str:
    lines = [line.strip() for line in body.splitlines() if MARKER in line] if isinstance(body, str) else []
    if len(lines) == 1:
        match = re.fullmatch(rf"<!-- {MARKER} ({COMMIT.pattern}) -->", lines[0])
        if match:
            return match[1]
    raise ReleaseError("release is missing unambiguous tested commit metadata")


def git(repo: Path, *args: str) -> str:
    """Run Git with the given checkout and without inherited Git overrides."""
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ATTR_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    command = [
        git_command(), "-C", str(repo), "-c", f"core.hooksPath={os.devnull}",
        "-c", "core.fsmonitor=false", "-c", "credential.helper=",
        "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
        "-c", "protocol.file.allow=always", "-c", "http.followRedirects=false",
        "-c", "http.sslVerify=true", *args,
    ]
    try:
        result = subprocess.run(command, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReleaseError(f"Git {args[0]} failed: {error}") from error
    if result.returncode:
        raise ReleaseError(f"Git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def _latest() -> tuple[str, str]:
    request = Request(LATEST_URL, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "agent-harness-release-resolver",
    })
    try:
        with urlopen(request, timeout=15) as response:
            release = json.load(response)
    except HTTPError as error:
        raise ReleaseError(f"GitHub latest release request failed (HTTP {error.code})") from error
    except (URLError, OSError, ValueError) as error:
        raise ReleaseError(f"could not read GitHub latest release: {error}") from error
    if (not isinstance(release, dict) or release.get("draft") is not False
            or release.get("prerelease") is not False or not release.get("published_at")):
        raise ReleaseError("GitHub latest release is not a published stable release")
    tag = release.get("tag_name")
    if not isinstance(tag, str) or not tag.startswith("v") or not VERSION.fullmatch(tag[1:]):
        raise ReleaseError("GitHub latest release has an invalid stable version tag")
    return tag[1:], published_commit(release.get("body"))


def fetch(repo: Path, version: str = "latest", known: dict[str, str] | None = None) -> tuple[str, str]:
    """Fetch one tag into an isolated repository and validate its commit without checking it out.

    Explicit version pins bypass GitHub Release publication status.
    """
    expected = None
    if version == "latest":
        version, expected = _latest()
    elif not VERSION.fullmatch(version):
        raise ReleaseError("expected latest or a bare X.Y.Z version")

    prior = (known or {}).get(version)
    if git(repo, "ls-remote", "--get-url", "--", URL) != URL:
        raise ReleaseError("Git rewrites the official repository URL")
    tag = f"v{version}"
    ref = f"refs/agent-harness/resolve/{uuid4().hex}"
    try:
        git(repo, "fetch", "--depth=1", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
            "--no-auto-gc", "--no-prune", "--no-prune-tags", "--refmap=", "--",
            URL, f"refs/tags/{tag}:{ref}")
        commit = git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
        if not COMMIT.fullmatch(commit):
            raise ReleaseError(f"{tag} does not resolve to a valid commit")
        if prior is not None and commit != prior:
            raise ReleaseError(f"{tag} no longer points at the previously recorded commit")
        if expected is not None and commit != expected:
            raise ReleaseError(f"{tag} does not match the published tested commit")
        entry = git(repo, "ls-tree", commit, "--", "VERSION")
        if (not entry.startswith(("100644 blob ", "100755 blob "))
                or git(repo, "show", f"{commit}:VERSION") != version):
            raise ReleaseError(f"{tag} does not match VERSION")
        return version, commit
    finally:
        git(repo, "update-ref", "-d", ref)

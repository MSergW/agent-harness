"""One disposable, offline PR trial. The caller owns the private directory and cleanup."""
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Callable

MAIN = "refs/heads/main"
TASK = "refs/heads/task/example"
PR = b'{"number":1,"state":"open","base":"main","head":"task/example"}\n'


def _git(directory, *args):
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")
           if k in os.environ}
    env.update(HOME=str(directory), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_ATTR_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file", GIT_NO_REPLACE_OBJECTS="1")
    return subprocess.check_output(
        ["git", "-c", "user.name=Trial", "-c", "user.email=trial@example.invalid",
         "-c", f"core.hooksPath={os.devnull}", "-c", "core.autocrlf=false", *args],
        cwd=directory, env=env, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE,
        timeout=15).decode("utf-8").removesuffix("\n")


def publish(root: Path, action: str, marker: str, vector: dict,
            emit: Callable[[dict], None], event: Callable[[str], None]) -> dict:
    """Emit synchronously. An exception stops this trial, without retrying any action."""
    if (action not in ("open", "update") or not isinstance(marker, str)
            or not re.fullmatch("[0-9a-f]{16}", marker)
            or vector != {"input": "  " + marker + "  ", "expected": marker}):
        raise ValueError("invalid trial action or worker result")
    root = root.resolve(strict=True)
    if any(root.iterdir()):
        raise ValueError("trial requires an empty directory")
    repo, remote, pr = root / "repo", root / "remote.git", root / "pr.json"
    repo.mkdir()
    cases = repo / "cases.json"

    def git(*args):
        return _git(repo, *args)

    def commit(contents):
        cases.write_bytes(contents)
        git("add", "cases.json")
        git("commit", "-m", "Record trial cases")
        return git("rev-parse", "HEAD")

    git("init", "--template=", "-b", "main")
    git("commit", "--allow-empty", "-m", "Trial base")
    base = git("rev-parse", "HEAD")
    updating = action == "update"
    previous = None
    if updating:
        git("switch", "-c", "task/example")
        previous = commit(b'{}\n')
        pr.write_bytes(PR)
    _git(root, "clone", "--bare", "--no-local", "--template=", "repo", "remote.git")
    if not updating:
        git("switch", "-c", "task/example")
    configs = {p: p.read_bytes() for p in (repo / ".git/config", remote / "config")}
    head = commit((json.dumps(vector, sort_keys=True) + "\n").encode())

    def observe(expected_head, opened):
        if any(p.read_bytes() != data for p, data in configs.items()):
            raise RuntimeError("trial Git configuration changed")
        if git("symbolic-ref", "HEAD") != TASK or git("rev-parse", MAIN, TASK) != f"{base}\n{head}":
            raise RuntimeError("local branch changed")
        lines = git("ls-remote", "--refs", str(remote)).splitlines()
        refs = {ref: oid for oid, ref in (line.split("\t") for line in lines)}
        expected = {MAIN: base}
        if expected_head:
            expected[TASK] = expected_head
        if refs != expected:
            raise RuntimeError("remote tips changed")
        state = pr.read_bytes() if os.path.lexists(pr) else None
        if state != (PR if opened else None):
            raise RuntimeError("simulated PR changed")
        return refs, json.loads(state)["number"] if state else None

    # Review the complete committed range, independently of the working copy.
    files = git("diff", "--name-only", base, head).splitlines()
    parents = [f"{head} {previous}", f"{previous} {base}"] if updating else [f"{head} {base}"]
    if files != ["cases.json"] or git("rev-list", "--parents", f"{base}..{head}").splitlines() != parents:
        raise RuntimeError("unexpected trial range")
    for revision in ([previous, head] if updating else [head]):
        if not re.fullmatch(r"100644 blob [a-f0-9]+\tcases\.json", git("ls-tree", "-r", revision)):
            raise RuntimeError("unexpected trial files")
    if updating and git("show", f"{previous}:cases.json") != "{}":
        raise RuntimeError("unexpected previous case")
    committed = git("show", f"{head}:cases.json")
    if committed != json.dumps({"input": f"  {marker}  ", "expected": marker}, sort_keys=True):
        raise RuntimeError("unexpected committed case")
    event("review")
    case = json.loads(committed)
    if case["input"].strip() != case["expected"]:
        raise RuntimeError("trial check failed")
    event("check")

    def push():
        event("push-start")
        git("push", "--no-follow-tags", str(remote), f"{head}:{TASK}")
        event("push")
        if updating:
            event("update")  # The simulated open PR follows its source branch.
        observe(head, updating)
        event("readback")

    if not updating:
        observe(None, False)
        push()
    before = previous or head
    refs, number = observe(before, updating)
    emit(dict(action=action, simulation=True, base=base, head=head,
              remote_base=refs[MAIN], remote_head=refs[TASK], pr=number, files=files,
              review=dict(base=base, head=head, result="OK"),
              checks=[dict(base=base, head=head, result="PASS")], gaps=[]))
    observe(before, updating)
    if updating:
        push()
    else:
        event("open-start")
        with pr.open("xb") as stream:
            stream.write(PR)
        event("open")
    _, number = observe(head, True)
    return dict(base=base, head=head, pr=number)

"""Reversible publication of a verified checkout and its generated profiles.

The caller holds the maintenance lock. Preserve the entire old detached checkout
until commit, so rollback needs neither the network nor a ref in the new repo.
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile

import install
from links import redirected
from platform_io import private_file, private_temp


# Use the target release's templates, but render for the final absolute root.
# AGENTS_SRC still points into the stage. Compare both hook modes before moving.
_PREVIEW = """
import hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import install
root = Path(sys.argv[2])
install.HOME_KERNEL = root
install.GUARD_SCRIPT = root / 'core/hooks/guard.py'
clients = sys.argv[3:]
paths = install.client_paths(None)
profiles = {}
for client in clients:
    for role in install.AGENT_ROLES:
        ext = '.toml' if client == 'codex' else '.md'
        dst = paths['agents'][client] / ('ah-' + role + ext)
        data = install.render_native_profile(client, role).replace('\\n', os.linesep).encode()
        profiles[str(dst)] = hashlib.sha256(data).hexdigest()
hooks = [install.render_hook_config(c, start) for c in clients for start in (False, True)]
print(json.dumps([profiles, hooks]))
"""


def _run(*args):
    result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", *args],
                            capture_output=True, encoding="utf-8")
    if result.returncode:
        raise ValueError(f"incompatible or failed installer: {result.stderr.strip()}")
    return result.stdout


def render(checkout, root, clients):
    def preview(tree):
        if not (tree / "core/hooks/guard.py").is_file() or not (tree / "entry/SKILL.md").is_file():
            raise ValueError("release lacks required hook or skill")
        return json.loads(_run("-c", _PREVIEW, tree / "core/scripts", root, *clients))

    profiles, hooks = preview(checkout)
    if checkout != root and root.exists() and preview(root)[1] != hooks:
        raise ValueError("incompatible hook templates; review project hooks before updating")
    return profiles


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _sync(directory):
    if os.name != "nt":
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _write(path, data, mode=None, *, check_temp=None, recheck=None):
    """Atomic byte publication. New files are private by default."""
    if not path.is_absolute() and os.name != "nt":
        # NamedTemporaryFile would expand the pinned working directory to
        # an absolute path, opening the door to a second path resolution.
        tmp = open(secrets.token_hex(16), "x", encoding="utf-8",
                   opener=lambda name, flags: os.open(name, flags, 0o600))
    else:
        tmp = private_temp(path.parent)
    name = Path(tmp.name)
    try:
        with tmp:
            if check_temp is not None:
                check_temp(tmp.fileno())
            tmp.buffer.write(data)
            if mode is not None and hasattr(os, "fchmod"):
                os.fchmod(tmp.fileno(), mode)
            tmp.flush()
            os.fsync(tmp.fileno())
        if recheck is not None:
            recheck()
        os.replace(name, path)
        _sync(path.parent)
    finally:
        name.unlink(missing_ok=True)


def _move(src, dst):
    if os.path.lexists(dst):
        raise ValueError(f"unexpected checkout at {dst}")
    src.rename(dst)
    _sync(dst.parent)
    _sync(src.parent)


def discard(path):
    def retry(fn, name, exc):
        if os.name != "nt" or not isinstance(exc[1], PermissionError) or redirected(Path(name)):
            raise exc[1]
        os.chmod(name, stat.S_IWRITE)
        fn(name)

    if redirected(path):
        raise ValueError(f"refusing linked checkout: {path}")
    shutil.rmtree(path, onerror=retry)


def _read(path):
    if not os.path.lexists(path):
        return None
    if redirected(path) or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"unexpected file: {path}")
    return path.read_bytes()


def _existing(path, expected):
    data = _read(path)
    if (None if data is None else _digest(data)) not in expected:
        raise ValueError(f"unexpected contents at {path}; preserve and reconcile before recovery")
    return data


def _check_link(path, root):
    if not install._is_link(path) or path.resolve() != root / "entry":
        raise ValueError(f"unexpected skill link: {path}")


def _identity(path):
    info = path.stat()
    return [info.st_dev, info.st_ino]


@contextmanager
def _bound(directory, expected):
    """Pin one directory for relative file operations in this single-threaded CLI.

    On POSIX the cwd references the directory even if renamed, and Windows
    locks the current directory. Never run subprocesses inside this scope.
    """
    previous = Path.cwd()
    if redirected(directory):
        raise ValueError(f"redirected directory: {directory}")
    os.chdir(directory)
    try:
        if _identity(Path(".")) != expected or Path.cwd() != directory:
            raise ValueError(f"directory changed: {directory}")
        yield
    finally:
        os.chdir(previous)


def _client_dirs(state):
    return {Path(name).parent for name in (*state["links"].values(), *state["profiles"])}


def _prepare_dirs(record):
    # Create missing paths one component at a time under a pinned parent.
    # Journal their identities before starting the installer.
    parents = record["parents"] = {}
    for folder in _client_dirs(record["new"]):
        missing = []
        ancestor = folder
        while not os.path.lexists(ancestor):
            missing.append(ancestor)
            ancestor = ancestor.parent
        identity = _identity(ancestor)
        for directory in reversed(missing):
            with _bound(directory.parent, identity):
                child = Path(directory.name)
                child.mkdir()
                identity = _identity(child)
        parents[str(folder)] = identity


@contextmanager
def _client_path(path, record):
    if any(redirected(p) for p in path.parents):
        raise ValueError(f"redirected client directory: {path.parent}")
    with _bound(path.parent, record["parents"][str(path.parent)]):
        yield Path(path.name)


def _snapshot(private, old, new):
    # The journal includes exact old bytes and modes, not just a recipe to
    # regenerate them. No paths from the backup are used as write destinations.
    profiles = {}
    for name in new["profiles"]:
        path = Path(name)
        data = _existing(path, [(old or {}).get("profiles", {}).get(name)])
        if data is not None:
            profiles[name] = [data.decode("utf-8"), stat.S_IMODE(path.stat().st_mode)]
    state = _read(private / "state.json")
    if (json.loads(state) if state is not None else None) != old:
        raise ValueError("managed state changed during preparation")
    return dict(old=old, new=new, profiles=profiles,
                state=state.decode("utf-8") if state is not None else None)


def _phase(private, record, phase):
    record["phase"] = phase
    _write(private / "journal.json", json.dumps(record).encode())


def _inventory(tree):
    """Include directory identities so recreated or redirected paths fail closed."""
    inventory = {}

    def visit(path):
        if redirected(path):
            raise ValueError(f"unexpected link in retired checkout: {path}")
        info = path.stat()
        key = str(path.relative_to(tree))
        if stat.S_ISDIR(info.st_mode):
            inventory[key] = [info.st_dev, info.st_ino]
            for child in path.iterdir():
                visit(child)
        else:
            inventory[key] = [info.st_dev, info.st_ino, _digest(_read(path))]

    visit(tree)
    return inventory


def _remove_recorded(tree, remaining):
    # Walk the *recorded* entries children first. Do not rediscover paths
    # during removal. A late arrival will prevent rmdir and survive a retry.
    parent_id = _identity(tree.parent)
    for relative, expected in reversed(list(remaining.items())):
        path = tree / relative
        parent = remaining[str(path.parent.relative_to(tree))] if path != tree else parent_id
        with _bound(path.parent, parent):
            child = Path(path.name)
            if redirected(child) or _identity(child) != expected[:2]:
                raise ValueError(f"retired checkout changed during cleanup: {path}")
            if len(expected) == 2:
                child.rmdir()
            else:
                _existing(child, [expected[2]])
                if os.name == "nt" and not child.stat().st_mode & stat.S_IWRITE:
                    child.chmod(stat.S_IWRITE)
                child.unlink()


def _retire(tree, state, record, validate):
    # Once removal starts a complete Git validation is impossible. A retry
    # accepts only an unchanged subset of the files already cleared for removal.
    remaining = _inventory(tree)
    if "retiring" not in record:
        validate(state, checkout=tree, files=False)
        record["retiring"] = remaining
        _phase(tree.parent, record, record["phase"])
    elif any(record["retiring"].get(k) != v for k, v in remaining.items()):
        raise ValueError(f"retired checkout changed during cleanup: {tree}")
    _remove_recorded(tree, remaining)


def _install(root, private, record):
    """An orphaned installer must never keep writing live profiles after a crash."""
    new, old = record["new"], record["old"] or {}
    clients = new["clients"]
    paths = install.client_paths(None)
    generated = {}
    with tempfile.TemporaryDirectory(dir=private) as tmp:
        _run(root / "core/scripts/install.py", "global", "--clients", ",".join(clients),
             "--target-home", tmp)
        scratch = install.client_paths(tmp)
        for client in clients:
            _check_link(scratch["skills"][client], root)
            for path in scratch["agents"][client].iterdir():
                name = str(paths["agents"][client] / path.name)
                generated[name] = _existing(path, [new["profiles"][name]])
    if generated.keys() != new["profiles"].keys():
        raise ValueError("incomplete installer output")

    install.ENTRY_DIR = root / "entry"
    for client in clients:
        with _client_path(paths["skills"][client], record) as link:
            if client not in old.get("clients", []):
                install._link_entry(link)
                _sync(link.parent)
            _check_link(link, root)
    for name, data in generated.items():
        with _client_path(Path(name), record) as dst:
            before = _existing(dst, [old.get("profiles", {}).get(name)])
            if data != before:
                _write(dst, data, record["profiles"][name][1] if before is not None else None)


def _check_state(private, *allowed):
    state = private / "state.json"
    current = _read(state)
    if current is not None:
        private_file(state)
        current = json.loads(current, object_pairs_hook=install._unique_settings)
    if current not in allowed:
        raise ValueError("unexpected state during recovery")


def _restore_files(root, private, record):
    old, new = record["old"] or {}, record["new"]
    _check_state(private, record["old"], new)
    for name, digest in new["profiles"].items():
        with _client_path(Path(name), record) as path:
            previous = old.get("profiles", {}).get(name)
            current = _existing(path, [previous, digest])
            if previous is None:
                if current is not None:
                    path.unlink()
                    _sync(path.parent)
            else:
                text, mode = record["profiles"][name]
                if _digest(text.encode()) != previous or type(mode) is not int or not 0 <= mode <= 0o777:
                    raise ValueError("invalid profile backup")
                if current != text.encode():
                    _write(path, text.encode(), mode)

    for client, name in new["links"].items():
        if client not in old.get("clients", []):
            with _client_path(Path(name), record) as path:
                if os.path.lexists(path):
                    _check_link(path, root)
                    install._remove_link(path)
                    _sync(path.parent)

    state = private / "state.json"
    if record["old"] is None:
        state.unlink(missing_ok=True)
    elif json.loads(record["state"]) == record["old"]:
        _write(state, record["state"].encode())
    else:
        raise ValueError("invalid previous state")


def recover(root, private, validate):
    """Idempotent recovery, including interruption between the two renames."""
    journal = private / "journal.json"
    if not os.path.lexists(journal):
        return
    private_file(journal)
    record = json.loads(journal.read_bytes(), object_pairs_hook=install._unique_settings)
    old, new = record["old"], record["new"]
    for state in (old, new):
        validate(state, checkout=False, files=False)
    stage, previous = private / "stage", private / "previous"
    swap = old is None or old["identity"] != new["identity"]
    if record["phase"] == "committed":
        _check_state(private, new)
        validate(new)
        if swap and old and os.path.lexists(previous):
            try:
                _retire(previous, old, record, validate)
            except (OSError, ValueError, RuntimeError) as error:
                raise ValueError(f"update committed but cleanup failed at {previous}: {error}. "
                                 "Preserve local changes and run recover using ah-bootstrap.pyz") from error
    else:
        if record["phase"] not in ("prepared", "installing", "restoring", "restored"):
            raise ValueError("invalid recovery phase")
        if record["phase"] != "restored":
            # Do not disturb live files if the rollback copy was moved or edited.
            if old:
                location = previous if swap and os.path.lexists(previous) else root
                validate(old, checkout=location, files=False)
            if swap:
                target = stage if os.path.lexists(stage) else root
                validate(new, checkout=target, files=False)
            if record["phase"] != "prepared":
                _phase(private, record, "restoring")
                _restore_files(root, private, record)
            if swap:
                if not os.path.lexists(stage):
                    _move(root, stage)
                if old and not os.path.lexists(root):
                    _move(previous, root)
            validate(old)
            _phase(private, record, "restored")
        _check_state(private, old)
        validate(old)
        if swap and os.path.lexists(stage):
            _retire(stage, new, record, validate)
    journal.unlink()
    _sync(private)


def apply(root, private, stage, old, new, validate):
    previous = private / "previous"
    if os.path.lexists(previous) or os.path.lexists(private / "journal.json"):
        raise ValueError("unfinished transaction; run recover")
    if stage is not None:
        if stage != private / "stage":
            raise ValueError("unexpected stage path")
        validate(new, checkout=stage, files=False)
    validate(old)
    record = _snapshot(private, old, new)
    _phase(private, record, "prepared")
    try:
        if stage is not None:
            if old:
                _move(root, previous)
            _move(stage, root)
        _prepare_dirs(record)
        _phase(private, record, "installing")
        _install(root, private, record)
        validate(new)
        _check_state(private, old)
        _write(private / "state.json", json.dumps(new).encode())
        _phase(private, record, "committed")
    except Exception:
        try:
            recover(root, private, validate)
        except Exception as error:
            raise ValueError(f"rollback incomplete; run recover: {error}") from error
        raise
    recover(root, private, validate)

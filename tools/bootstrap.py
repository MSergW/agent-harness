"""Install, update or recover a shared Agent Harness checkout. Close clients first."""
import argparse
from contextlib import contextmanager
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/scripts"))
import install
from links import redirected
from platform_io import private_directory, private_file
import releases
import transaction


HOME = Path.home().resolve()
ROOT = HOME / ".local/share/agent-harness"
PRIVATE = ROOT.with_name(".agent-harness")
STATE = PRIVATE / "state.json"
JOURNAL = PRIVATE / "journal.json"
DESKTOP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}


@contextmanager
def maintenance():
    """OS-owned, nonblocking and released on exit. Even a fresh preview leaves no lock file."""
    if os.name == "nt":
        import ctypes
        from ctypes.wintypes import HANDLE

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = HANDLE
        name = hashlib.sha256(str(HOME).casefold().encode()).hexdigest()
        handle = kernel.CreateMutexW(None, False, "Global\\agent-harness-" + name)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
                raise ValueError("another installation operation is running")
            yield
        finally:
            kernel.CloseHandle(HANDLE(handle))
    else:
        import fcntl

        fd = os.open(HOME, os.O_RDONLY)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("another installation operation is running") from None
            yield
        finally:
            os.close(fd)


def plain_path(path):
    if not path.is_absolute() or ".." in path.parts or any(redirected(p) for p in (path, *path.parents)):
        raise ValueError(f"expected an absolute path without links or junctions: {path}")


def destinations(clients):
    paths = install.client_paths(None)
    links = {c: str(paths["skills"][c]) for c in clients}
    profiles = set()
    for client in clients:
        ext = ".toml" if client == "codex" else ".md"
        for role in install.AGENT_ROLES:
            profiles.add(str(paths["agents"][client] / f"ah-{role}{ext}"))
    targets = {Path(p) for p in [*links.values(), *profiles]}
    if len(targets) != len(clients) * (1 + len(install.AGENT_ROLES)):
        raise ValueError("overlapping client destinations")
    for path in targets:
        plain_path(path.parent)
        if any(p in targets or p in (ROOT, PRIVATE) for p in path.parents):
            raise ValueError(f"unsafe client destination: {path}")
    return links, profiles


def identity(path):
    info = path.stat()
    return [info.st_dev, info.st_ino]


def single_file(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"expected a regular file without links: {path}")
    return info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode)


def lossless_float(value):
    number = float(value)
    if Decimal(str(number)) != Decimal(value):
        raise ValueError("JSON number cannot round-trip")
    return number


def reject_mac_acl(fd):
    """macOS reports ENOENT on an open descriptor with no extended ACL."""
    import ctypes
    import errno

    libc = ctypes.CDLL(None, use_errno=True)
    libc.acl_get_fd_np.restype = ctypes.c_void_p
    ctypes.set_errno(0)
    acl = libc.acl_get_fd_np(fd, 0x100)  # ACL_TYPE_EXTENDED from sys/acl.h
    if acl:
        libc.acl_free(ctypes.c_void_p(acl))
        raise ValueError("cannot safely replace Antigravity settings with an extended ACL")
    if ctypes.get_errno() != errno.ENOENT:
        raise ValueError("could not check Antigravity settings ACL")


def antigravity_settings():
    """Prepare a separate, in-memory change. Never journal the user's config."""
    settings = HOME / ".gemini/config/config.json"
    language = HOME / ".config/agent-harness/language"
    if not str(HOME).isprintable() or re.search(r"[()*?{}\[\]\\]", str(HOME)):
        raise ValueError("unsafe home path for literal Antigravity permissions")
    plain_path(language)
    target = single_file(language)
    plain_path(settings)
    directory = settings.parent
    ancestor = next(p for p in settings.parents if p.exists())
    anchor = identity(ancestor)
    owner = (os.geteuid(), directory.stat().st_gid) if ancestor == directory else None
    name = Path(settings.name)

    def check_file(fd):
        reject_mac_acl(fd)
        info = os.fstat(fd)
        if (info.st_uid, info.st_gid) != (owner or (os.geteuid(), os.stat(".").st_gid)):
            raise ValueError("cannot preserve Antigravity settings owner or group")
        return info

    def snapshot():
        fd = os.open(".", os.O_RDONLY)
        try:
            reject_mac_acl(fd)
        finally:
            os.close(fd)
        info = single_file(name)
        if info is None:
            return None, None
        with open(name, "rb", opener=lambda p, flags: os.open(p, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as f:
            current = check_file(f.fileno())
            if (current.st_dev, current.st_ino) != info[:2] or current.st_nlink != 1:
                raise ValueError("Antigravity settings changed")
            return (*info, current.st_ctime_ns), f.read()

    before, raw = None, None
    if directory == ancestor:
        with transaction._bound(directory, anchor):
            before, raw = snapshot()
    try:
        config = {} if raw is None else json.loads(raw.decode("utf-8"), parse_float=lossless_float,
                                                   object_pairs_hook=install._unique_settings)
        user = config.setdefault("userSettings", {})
        grants = user.setdefault("globalPermissionGrants", {})
        allow = grants.setdefault("allow", [])
        if not isinstance(allow, list) or not all(isinstance(item, str) for item in allow):
            raise ValueError
        rules = [f"read_file({path})" for path in (language, ROOT / "bin", ROOT / "core", ROOT / "VERSION")]
        missing = [rule for rule in rules if rule not in allow]
        allow.extend(missing)
        data = (json.dumps(config, indent=2, allow_nan=False) + "\n").encode()
    except (ValueError, AttributeError, RecursionError, ArithmeticError):
        raise ValueError(f"invalid Antigravity settings or permission list: {settings}") from None
    if missing:
        print(f"Planned Antigravity read permissions in {settings}", *missing, sep="\n")

    def publish():
        # Profile installation creates the config directory on a fresh install.
        plain_path(directory)
        parent = identity(directory)

        def recheck():
            for path in (ROOT / "bin", ROOT / "core", ROOT / "VERSION"):
                plain_path(path)
                if not (single_file(path) if path.name == "VERSION" else path.is_dir()):
                    raise ValueError(f"invalid permission target: {path}")
            plain_path(directory)
            plain_path(language)
            if (identity(ancestor) != anchor or identity(directory) != parent
                    or single_file(language) != target or snapshot() != (before, raw)):
                raise ValueError("Antigravity settings or language path changed")

        with transaction._bound(directory, parent):
            recheck()
            if missing:
                transaction._write(name, data, before[2] if before else None,
                                   check_temp=check_file, recheck=recheck)

    return publish


def fingerprint(checkout):
    """Include ignored files, empty directories, Git metadata and local refs.

    Compare the index semantically because a plain git status can refresh its
    stat cache. Refuse links before following any local Git configuration.
    """
    digest = hashlib.sha256()
    for folder, dirs, files in os.walk(checkout, onerror=raise_error):
        dirs.sort()
        for name in sorted(dirs + files):
            path = Path(folder) / name
            info = path.lstat()
            if redirected(path) or not (stat.S_ISDIR(info.st_mode) or
                                        (stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
                raise ValueError(f"unexpected file: {path}")
            # index_digest rejects tracked names after this filesystem check.
            relative = path.relative_to(checkout)
            if (stat.S_ISREG(info.st_mode) and name in DESKTOP_FILES
                    and not any(part.casefold() == ".git" for part in relative.parts)):
                continue
            relative = relative.as_posix()
            digest.update(os.fsencode(relative) + b"\0" + str(info.st_mode).encode() + b"\0")
            if stat.S_ISREG(info.st_mode) and relative != ".git/index":
                with path.open("rb") as stream:
                    digest.update(str(info.st_size).encode() + b"\0")
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(block)
    return digest.hexdigest()


def raise_error(error):
    raise error


def validate(state, checkout=ROOT, files=True):
    """Also used with checkout=False to validate journal paths before restoration."""
    plain_path(PRIVATE)
    plain_path(ROOT)
    if state is None:
        if checkout and os.path.lexists(checkout):
            raise ValueError(f"destination exists: {checkout}; inspect and migrate separately")
        return
    clients = state["clients"]
    if (state["root"] != str(ROOT) or not isinstance(clients, list) or not clients
            or len(set(clients)) != len(clients) or not set(clients) <= set(install.CLIENTS)
            or not releases.VERSION.fullmatch(state["version"])
            or not releases.COMMIT.fullmatch(state["sha"])
            or state["known"][state["version"]] != state["sha"]):
        raise ValueError("invalid managed installation state")
    links, profiles = destinations(clients)
    if (state["links"] != links or set(state["profiles"]) != profiles
            or not all(re.fullmatch("[0-9a-f]{64}", digest) for digest in state["profiles"].values())):
        raise ValueError("client paths changed; check CODEX_HOME and CLAUDE_CONFIG_DIR")
    if checkout:
        plain_path(checkout)
        if (identity(checkout) != state["identity"] or fingerprint(checkout) != state["tree"]
                or (checkout / ".git/HEAD").read_text().strip() != state["sha"]
                or releases.git(checkout, "config", "--get-all", "remote.origin.url") != releases.URL
                or index_digest(checkout) != state["index"]):
            raise ValueError("managed checkout changed; preserve local work before updating")
    if files:
        for name in links.values():
            path = Path(name)
            if not install._is_link(path) or path.resolve(strict=True) != ROOT / "entry":
                raise ValueError(f"unexpected skill link: {path}")
        for name, digest in state["profiles"].items():
            path = Path(name)
            if (redirected(path) or not path.is_file() or path.stat().st_nlink != 1
                    or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
                raise ValueError(f"changed profile: {path}")


def index_digest(checkout):
    entries = releases.git(checkout, "ls-files", "-v", "--stage", "-z")
    for entry in entries.split("\0"):
        path = entry.partition("\t")[2]
        if path.rsplit("/", 1)[-1] in DESKTOP_FILES:
            raise ValueError(f"tracked desktop metadata in checkout: {path}")
    return hashlib.sha256(entries.encode()).hexdigest()


@contextmanager
def staging(dry_run):
    if dry_run:
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp).resolve() / "stage"
            stage.mkdir()
            yield stage
        return
    private_directory(PRIVATE)
    stage = PRIVATE / "stage"
    stage.mkdir()
    try:
        yield stage
    finally:
        if not os.path.lexists(JOURNAL) and os.path.lexists(stage):
            transaction.discard(stage)


def check_launcher(tree, version):
    # The original 2.0.0 tag only shipped the Bash launcher.
    legacy_bash = version == "2.0.0" and os.name != "nt"
    for name in (("ah",) if legacy_bash else ("ah", "ah.ps1", "ah.py")):
        path = tree / "bin" / name
        if not path.is_file() or redirected(path):
            raise ValueError(f"missing or invalid launcher: {path}")
    if os.name == "nt":
        command = [sys.executable, "-I", "-B", "-X", "utf8", tree / "bin/ah.py"]
    else:
        command = [tree / "bin/ah"]
    result = subprocess.run([*command, "--version"], capture_output=True, encoding="utf-8", timeout=30)
    if result.returncode or result.stdout.strip() != f"Agent Harness {version}":
        raise ValueError(f"launcher did not report Agent Harness {version}")


def prepare(args, old, clients, stage):
    tree = stage or ROOT
    known = dict(old["known"]) if old else {}
    if stage is not None:
        releases.git(stage, "init", "--template=")
        releases.git(stage, "remote", "add", "origin", releases.URL)
        version, sha = releases.fetch(stage, args.version, known)
        if old and sha == old["sha"]:
            print(f"Already installed {version} at {ROOT}")
            return
        known[version] = sha
        releases.git(stage, "checkout", "--detach", sha)
    else:
        version, sha = old["version"], old["sha"]

    check_launcher(tree, version)
    links, profiles = destinations(clients)
    for name in [*links.values(), *profiles]:
        if old and (name in old["links"].values() or name in old["profiles"]):
            continue
        if os.path.lexists(name):
            raise ValueError(f"destination already exists: {name}")
    new = dict(root=str(ROOT), identity=identity(tree), tree=fingerprint(tree), index=index_digest(tree),
               version=version, sha=sha, known=known, clients=clients, links=links,
               profiles=transaction.render(tree, ROOT, clients))
    validate(new, checkout=False, files=False)
    print(f"{old['version'] if old else 'absent'} -> {version} at {ROOT}")
    print(*links.values(), *sorted(profiles), sep="\n")
    if not args.dry_run:
        transaction.apply(ROOT, PRIVATE, stage, old, new, validate)


def run(args):
    plain_path(PRIVATE)
    plain_path(ROOT)
    if os.path.lexists(PRIVATE):
        private_directory(PRIVATE)
    if args.command == "recover":
        transaction.recover(ROOT, PRIVATE, validate)
    if os.path.lexists(JOURNAL):
        raise ValueError("unfinished transaction; run bootstrap recover")
    for path in (PRIVATE / "previous", PRIVATE / "stage"):
        if os.path.lexists(path):
            raise ValueError(f"no journal for {path}; inspect and move it aside before retrying")
    if args.command == "recover":
        print("No pending transaction")
        return
    requested = install.parse_clients(args.clients) if args.command != "update" else []
    old = None
    if args.command == "install":
        if os.path.lexists(STATE):
            raise ValueError("managed state already exists; use update or recover")
        clients = requested
    else:
        if not os.path.lexists(STATE):
            raise ValueError("no managed installation; inspect existing snapshots before migration")
        private_file(STATE)
        old = json.loads(STATE.read_bytes(), object_pairs_hook=install._unique_settings)
        clients = old["clients"].copy()
    validate(old)
    publish = antigravity_settings() if sys.platform == "darwin" and "antigravity" in requested else None
    if args.command == "add":
        for client in requested:
            if client not in clients:
                clients.append(client)
        prepare(args, old, clients, None)
    else:
        with staging(args.dry_run) as stage:
            prepare(args, old, clients, stage)
    if publish and not args.dry_run:
        try:
            publish()
            print("Antigravity read rules verified in config.json")
        except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as error:
            raise ValueError(f"profiles installed but Antigravity permissions unconfirmed: {error}. "
                             "Close clients, check settings and retry with the current "
                             "ah-bootstrap.pyz add --clients antigravity") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("install", "update", "add"):
        command = sub.add_parser(name)
        if name != "add":
            command.add_argument("version", nargs="?", default="latest", metavar="latest|X.Y.Z")
        if name != "update":
            command.add_argument("--clients", required=True, help="all or comma-separated clients. "
                                 "On macOS, antigravity or all adds global read permissions for "
                                 "the default language file and managed bin, core and VERSION")
        command.add_argument("--dry-run", action="store_true")
    sub.add_parser("recover")
    args = parser.parse_args()
    if hasattr(args, "clients") and not args.clients.strip():
        parser.error("select at least one client")
    if Path.cwd().is_relative_to(ROOT):
        raise ValueError("run from outside the managed checkout")
    with maintenance():
        run(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Agent Harness: {error}")

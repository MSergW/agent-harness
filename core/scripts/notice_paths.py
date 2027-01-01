"""Private per-user namespace for short POSIX socket and settings paths."""
from contextlib import contextmanager
import os
from pathlib import Path
import stat


def check_directory(path, uid):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != uid
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("unsafe notice directory")


def private_base(*, create=False):
    # /tmp is a system symlink to /private/tmp on macOS.
    parent = Path("/tmp").resolve(strict=True)
    for path in (parent, *parent.parents):
        info = path.lstat()
        if (info.st_uid != 0 or not stat.S_ISDIR(info.st_mode)
                or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX)):
            raise ValueError("unsafe temporary root")
    uid = os.geteuid()
    base = parent / f"ah-notice-{uid}"
    if create:
        try:
            base.mkdir(mode=0o700)
        except FileExistsError:
            pass
    check_directory(base, uid)
    return base


def check_address(address):
    path = Path(address)
    if path.name != "notify.sock" or path.parent.parent != private_base() or not path.parent.name.startswith("s-"):
        raise ValueError("invalid notice address")
    check_directory(path.parent, os.geteuid())
    info = path.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600:
        raise ValueError("unsafe notice socket")


@contextmanager
def exclusive(base, *, wait=True):
    """Serialize project changes with the existing per-user window queue."""
    import fcntl
    fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        yield
    finally:
        os.close(fd)

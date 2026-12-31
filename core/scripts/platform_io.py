"""Local locks and private conversation storage, including native Windows."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import stat
import tempfile

if os.name == "nt":
    import ctypes as c
    from ctypes.wintypes import BOOL, DWORD, HANDLE, LPWSTR, WORD
    import msvcrt

    from links import redirected

    kernel = c.WinDLL("kernel32", use_last_error=True)
    security = c.WinDLL("advapi32", use_last_error=True)
    pointer = c.c_void_p
    kernel.CreateFileW.restype = HANDLE

    class SecurityAttributes(c.Structure):
        _fields_ = [("length", DWORD), ("descriptor", pointer), ("inherit", BOOL)]

    class ACL(c.Structure):
        _fields_ = [("revision", WORD), ("size", WORD), ("count", WORD), ("reserved", WORD)]

    def _check(ok):
        if not ok:
            raise c.WinError(c.get_last_error())

    def _sid_string(sid):
        value = LPWSTR()
        _check(security.ConvertSidToStringSidW(sid, c.byref(value)))
        try:
            return value.value
        finally:
            kernel.LocalFree(value)

    def _user():
        # TOKEN_USER begins with a SID pointer. Query the process token (Windows 10+).
        token = HANDLE(-4)  # GetCurrentProcessToken pseudo-handle
        size = DWORD()
        security.GetTokenInformation(token, 1, None, 0, c.byref(size))
        data = c.create_string_buffer(size.value)
        _check(security.GetTokenInformation(token, 1, data, size, c.byref(size)))
        return _sid_string(pointer.from_buffer(data))

    def _private_acl(path):
        owner, acl, descriptor = pointer(), c.POINTER(ACL)(), pointer()
        # SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION
        error = security.GetNamedSecurityInfoW(str(path), 1, 5, c.byref(owner), None,
                                               c.byref(acl), None, c.byref(descriptor))
        if error:
            raise c.WinError(error)
        try:
            user = _user()
            if not owner or _sid_string(owner) != user or not acl:
                return False
            trusted = {user, "S-1-5-18", "S-1-5-32-544"}  # SYSTEM, Administrators
            for index in range(acl.contents.count):
                ace = pointer()
                _check(security.GetAce(acl, index, c.byref(ace)))
                kind = c.c_ubyte.from_address(ace.value).value
                if kind == 1:  # ACCESS_DENIED_ACE
                    continue
                # Only standard ACCESS_ALLOWED_ACE: 4-byte header, mask, SID.
                if kind != 0 or _sid_string(pointer(ace.value + 8)) not in trusted:
                    return False
            return True
        finally:
            kernel.LocalFree(descriptor)

    @contextmanager
    def _private_attributes():
        # Protect the DACL at creation, even under a shared parent. Explicitly
        # set owner too, since an elevated process can default to Administrators.
        user = _user()
        sddl = f"O:{user}D:P(A;OICI;FA;;;{user})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
        descriptor = pointer()
        _check(security.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, c.byref(descriptor), None))
        try:
            yield SecurityAttributes(c.sizeof(SecurityAttributes), descriptor, False)
        finally:
            kernel.LocalFree(descriptor)

    def _private_opener(path, flags):
        with _private_attributes() as attrs:
            # GENERIC_WRITE, no sharing, CREATE_NEW
            handle = kernel.CreateFileW(path, 0x40000000, 0, c.byref(attrs), 1, 0, None)
            _check(handle != HANDLE(-1).value)
            try:
                return msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
            except BaseException:
                kernel.CloseHandle(HANDLE(handle))
                raise

    def _reject_reparse(path):
        path = path.absolute()
        for part in (path, *path.parents):
            if redirected(part):
                raise ValueError(f"private paths cannot use reparse points: {part}")
else:
    import fcntl


def private_file(path):
    info = path.lstat()
    if os.name == "nt":
        _reject_reparse(path)
        if not stat.S_ISREG(info.st_mode) or not _private_acl(path):
            raise ValueError(f"use a private regular file owned by you (check ACL): {path}")
    elif not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
        raise ValueError(f"use a private regular file owned by you (chmod 600): {path}")


def private_directory(path):
    if os.name == "nt":
        _reject_reparse(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with _private_attributes() as attrs:
            if not kernel.CreateDirectoryW(str(path), c.byref(attrs)):
                if c.get_last_error() != 183:  # ERROR_ALREADY_EXISTS
                    raise c.WinError(c.get_last_error())
        _reject_reparse(path)
        if not path.is_dir() or not _private_acl(path):
            raise ValueError("use a private session directory owned by you (check ACL)")
    else:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        if path.is_symlink() or path.stat().st_mode & 0o077 or path.stat().st_uid != os.getuid():
            raise ValueError("use a private session directory (chmod 700)")


def private_temp(folder):
    if os.name == "nt":
        return open(folder / secrets.token_hex(16), "x", encoding="utf-8", opener=_private_opener)
    return tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False)


@contextmanager
def file_lock(path, *, blocking=True):
    """Closing the file releases the lock, including on process exit."""
    if os.name == "nt":
        _reject_reparse(path)
    with path.open("a+b") as lock:
        if os.name == "nt":
            # Byte ranges may extend past EOF. Never append data to the lock.
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(lock, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        yield


def private_scratch():
    """Never place snapshots or review diffs directly in a shared Windows TEMP."""
    if os.name != "nt":
        return None
    folder = Path.home() / ".agent-harness" / "scratch"
    private_directory(folder)
    return folder

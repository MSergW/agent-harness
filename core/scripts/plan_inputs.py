"""Protected inputs and a comparable evidence digest for single plan readings."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

from links import redirected
from platform_io import private_directory, private_file


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _regular_bytes(path, limit):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
        raise ValueError("choose a bounded regular file without links")

    def opener(name, flags):
        return os.open(name, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))

    with open(path, "rb", opener=opener) as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(before, opened) or opened.st_nlink != 1:
            raise ValueError("review input replaced")
        data = stream.read(limit + 1)
        after = path.lstat()
        if (len(data) > limit or len(data) != after.st_size or after.st_nlink != 1
                or not os.path.samestat(before, after) or before.st_ctime_ns != after.st_ctime_ns
                or before.st_mtime_ns != after.st_mtime_ns):
            raise ValueError("review input changed while reading")
    return data


class PlanInputs:
    def __init__(self, transport, filters, task, checkout):
        self.transport = transport
        self.filters = filters
        self.root, patterns, protected, identities = filters
        # A log itself can be a symlink. Protect both it and its target.
        for path in list(protected):
            if redirected(path):
                target = path.resolve(strict=True)
                protected.append(target)
                info = target.stat()
                identities.add((info.st_dev, info.st_ino))
        self.explicit = {}
        self.inline = set()
        self.evidence = []
        self.inventory = []
        # Two isolated provider homes can have different absolute storage paths.
        self.policy = [patterns, sorted(p.relative_to(self.root).as_posix()
                                        for p in protected if p.is_relative_to(self.root))]
        self.task = task
        self.checkout = checkout

    def _checked_path(self, path, scratch):
        base, *rules = self.filters
        if not path.is_relative_to(base):
            base = Path.home() / ".agent-harness/scratch"
            if not scratch or path.parent != base or any((p / ".git").exists() for p in (base, *base.parents)):
                raise ValueError("outside project, use a private file directly under ~/.agent-harness/scratch")
        rel = path.relative_to(base)
        if self.transport.excluded(rel, (base, *rules)):
            raise ValueError("private or excluded input")
        if any(redirected(p) for p in (*reversed(path.parents), path)) or path.resolve() != path:
            raise ValueError("linked review input")
        # Reject alternate spellings (including short names) that could bypass path filters.
        for p in (path, *path.parents):
            if p == base:
                break
            if p.name not in os.listdir(p.parent):
                raise ValueError("use the exact input path")
        if base != self.root:
            private_directory(base)
            private_file(path)
        return rel

    def read(self, raw, kind):
        """Only the assignment and owner goal can come from private scratch."""
        if kind == "brief" and raw == "-":
            data = sys.stdin.buffer.read(4 * self.transport.LIMIT + 1)
        else:
            path = Path(raw)
            rel = self._checked_path(path, kind in ("goal", "brief"))
            info = path.lstat()
            identity = (info.st_dev, info.st_ino)
            if kind != "context":
                self.inline.add(identity)
            elif identity in self.inline or path in self.explicit:
                raise ValueError("duplicate explicit attachment")
            data = _regular_bytes(path, 4 * self.transport.LIMIT)
            digest = _digest(data)
            if self.explicit.setdefault(path, digest) != digest:
                raise ValueError("review input changed between reads")
            if kind != "brief":
                self.evidence.append((kind, rel.as_posix() if kind != "goal" else None, digest))
        text = data.decode("utf-8")
        if len(text) > self.transport.LIMIT or not text.strip() or "\0" in text:
            raise ValueError("use bounded, nonempty UTF-8 review inputs without NUL")
        if kind in ("goal", "brief"):
            return text
        return {"path": rel.as_posix(), "text": text}

    def snapshot_file(self, rel):
        path = self.root / rel
        if any(redirected(p) for p in (path, *path.parents)):
            return None
        info = path.lstat()
        if info.st_nlink != 1 or info.st_size > 2_000_000:
            return None
        data = _regular_bytes(path, 2_000_000)
        if b"\0" in data:
            return None
        digest = _digest(data)
        if self.explicit.get(path, digest) != digest:
            raise ValueError("explicit input differs from checkout")
        self.inventory.append((rel.as_posix(), digest))
        return data

    def manifest(self, external):
        shared = [self.task, self.policy, self.checkout, external, self.evidence, sorted(self.inventory)]
        return _digest(json.dumps(shared, separators=(",", ":")).encode())

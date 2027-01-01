"""Read evidence for opt-in agy plan reviews. The answer is never telemetry."""
import json
import re
import sys

WINDOW = 46_080  # Observed second read offset with agy 1.6.7.
MAX_PARTS = 64  # Each required file adds a separate path permission to argv.


def split_file(path, limit=MAX_PARTS):
    """Split only temporary UTF-8 files, retaining no duplicate unsplit copy."""
    size = path.stat().st_size
    if size > limit * (WINDOW - 1):
        raise ValueError("too many agy parts, narrow the inputs")
    if size < WINDOW:
        return [path.name]
    names = []
    with path.open("rb") as source:
        while chunk := source.read(WINDOW):
            if len(names) >= limit:
                raise ValueError("too many agy parts, narrow the inputs")
            if len(chunk) == WINDOW:
                end = WINDOW - 1
                while chunk[end] & 0xC0 == 0x80:
                    end -= 1
                source.seek(end - WINDOW, 1)
                chunk = chunk[:end]
            part = path.with_name(f"{path.stem}-{len(names) + 1}{path.suffix}")
            part.write_bytes(chunk)
            names.append(part.name)
    path.unlink()
    return names


def _coverage(size, reads):
    # agy 1.6.7 supplied offsets and an opaque output string. Only an explicit
    # returned byte count (synthetic fixtures) can establish the end of a read.
    if not reads or min(start for start, _ in reads) != 0:
        return "incomplete"
    if all(count is None for _, count in reads):
        return "unobserved"
    end = 0
    for start, count in sorted(reads, key=lambda pair: pair[0]):
        if count is None or start > end or start + count > size:
            return "incomplete"
        end = max(end, start + count)
    return "verified_eof" if end == size else "incomplete"


def _failed(data):
    return (data.get("error") or data.get("is_error") or data.get("truncated") or data.get("is_truncated")
            or any(re.search("FAIL|ERROR|TRUNCAT|CANCEL|ABORT|DENIED|INCOMPLETE|TIMEOUT|PARTIAL",
                             str(data.get(field, "")), re.I) for field in ("state", "status")))


def parse_stream(stdout, folder, required, inventory):
    """Match only staged paths, without opening files named by the reader."""
    init = result = None
    reads = {name: [] for name in required}
    neighbors = set()
    started, completed = set(), set()
    for line in stdout.split("\n"):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or result is not None or _failed(row):
            raise ValueError("invalid agy event stream")
        event = row.get("event")
        if event == "init" and init is None and isinstance(row.get("init"), dict):
            init = row["init"]
            if _failed(init):
                raise ValueError("failed agy init")
        elif event == "result" and isinstance(row.get("result"), dict):
            result = row["result"]
        elif event == "step_update":
            step = row["step_update"]
            info = step.get("tool_info") or {}
            if _failed(step) or _failed(info):
                raise ValueError("failed agy step")
            tools = {name for name in (step.get("tool_name"), info.get("name")) if name}
            if not tools:
                continue
            if tools != {"read_file"}:
                raise ValueError("unexpected agy tool")
            params = info.get("parameters", {})
            path = (folder / params["Path"]).relative_to(folder)
            offset = params.get("ByteOffset", 0)
            name = path.as_posix()
            if name not in required and path not in inventory:
                raise ValueError("unexpected agy read")
            if type(offset) is not int or offset < 0:
                raise ValueError("failed agy read")
            key = (step.get("step_index"), path, offset)
            started.add(key)
            if not info.get("output") or any(
                re.search("RUNNING|PENDING|IN_PROGRESS|STARTED|QUEUED", str(data.get(field, "")), re.I)
                for data in (step, info) for field in ("state", "status")
            ):
                continue
            if not isinstance(info["output"], str):
                raise ValueError("invalid agy output")
            completed.add(key)
            if name in required:
                count = info.get("bytes_read")
                if offset >= required[name] or ("bytes_read" in info and (type(count) is not int or count <= 0)):
                    raise ValueError("invalid agy byte range")
                reads[name].append((offset, count))
            elif inventory[path] is not None:
                neighbors.add(inventory[path])
        elif not event or event in ("error", "init", "result"):
            raise ValueError("invalid agy event")
    if result is None or started != completed:
        raise ValueError("unfinished agy stream")
    states = {_coverage(size, reads[name]) for name, size in required.items()} if started else {"unobserved"}
    if ("incomplete" in states or result.get("truncated") or result.get("is_truncated")
            or result.get("status") == "TRUNCATED"):
        raise ValueError("incomplete agy read")
    coverage = "unobserved" if "unobserved" in states else "verified_eof"
    inspected = json.dumps(sorted(neighbors)) if started else "unobserved"
    print(f"read_telemetry={coverage} neighbor_reads={inspected}", file=sys.stderr)
    return init or {}, result

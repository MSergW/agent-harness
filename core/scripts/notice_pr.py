"""Validate and render one coordinator report before opening or updating a PR."""

from collections import Counter
import json
import re

if __package__:
    from .notice_fields import MAX_BYTES, _unique_object
else:
    from notice_fields import MAX_BYTES, _unique_object


_FIELDS = {"action", "simulation", "base", "head", "remote_base", "remote_head",
           "pr", "files", "review", "checks", "gaps"}
_PASS = ("PASS", "PASS_WITH_GAPS")
_RESULTS = (*_PASS, "FAIL", "BLOCKED", "INTERRUPTED")
_LIMIT = 8192


def _public(value):
    # A pipe would let a filename or gap introduce another panel field.
    return (isinstance(value, str) and 1 <= len(value) <= 512 and value == value.strip()
            and "|" not in value and value.isprintable())


def _path(value):
    return (_public(value) and "\\" not in value and not re.match(r"[a-zA-Z]:", value)
            and all(part not in ("", ".", "..") for part in value.split("/")))


def _validate(item):
    if (not isinstance(item, dict) or item.keys() != _FIELDS
            or item["action"] not in ("open", "update") or type(item["simulation"]) is not bool):
        raise ValueError("Invalid PR declaration")

    base, head = item["base"], item["head"]
    if not isinstance(base, str) or len(base) not in (40, 64):
        raise ValueError("Invalid PR base")

    def revision(value):
        return (isinstance(value, str) and len(value) == len(base)
                and re.fullmatch("[a-f0-9]+", value))

    if (not all(revision(item[key]) for key in ("base", "head", "remote_base", "remote_head"))
            or base == head or item["remote_base"] != base):
        raise ValueError("Invalid PR range")
    if item["action"] == "open":
        if item["pr"] is not None or item["remote_head"] != head:
            raise ValueError("Expected a published head for a new PR")
    elif type(item["pr"]) is not int or item["pr"] <= 0 or item["remote_head"] == head:
        raise ValueError("Expected an existing PR and previous remote head")

    files = item["files"]
    if (not isinstance(files, list) or not files or not all(map(_path, files))
            or len(files) != len(set(files))):
        raise ValueError("Invalid PR files")
    if item["review"] != {"base": base, "head": head, "result": "OK"}:
        raise ValueError("Expected successful review of PR range")

    checks = item["checks"]
    if not isinstance(checks, list) or not checks:
        raise ValueError("Missing PR checks")
    for check in checks:
        if (not isinstance(check, dict) or check.keys() != {"base", "head", "result"}
                or not revision(check["base"]) or not revision(check["head"])
                or check["base"] == check["head"] or check["result"] not in _RESULTS):
            raise ValueError("Invalid PR check")
    latest = checks[-1]
    if latest["base"] != base or latest["head"] != head or latest["result"] not in _PASS:
        raise ValueError("Expected latest check to pass on PR range")
    gaps = item["gaps"]
    if (not isinstance(gaps, list) or not all(map(_public, gaps))
            or bool(gaps) != (latest["result"] == "PASS_WITH_GAPS")):
        raise ValueError("Invalid PR gaps")


def _folders(files):
    """Summarize a large change by its top-level folders."""
    counts = Counter(name.split("/")[0] + "/" if "/" in name else "." for name in files)
    return [f"{folder}: {count}" for folder, count in sorted(counts.items())]


def _format(item, language, summary=False):
    ru = language == "ru"
    parts = ["id=pr-" + item["action"]]
    if item["simulation"]:
        parts.append("СИМУЛЯЦИЯ" if ru else "SIMULATION")
    if item["action"] == "open":
        parts.append("перед открытием PR" if ru else "before opening PR")
    else:
        parts.append(("перед обновлением PR #" if ru else "before updating PR #") + str(item["pr"]))
    parts.append("по данным координатора" if ru else "coordinator-reported")
    parts.extend([f"base={item['base']}", f"head={item['head']}"])
    if item["action"] == "update":
        label = "предыдущий head на сервере" if ru else "previous remote head"
        parts.append(f"{label}={item['remote_head']}")
    checks = item["checks"]
    parts.append("ревью=OK" if ru else "review=OK")
    label = "последняя проверка" if ru else "latest check"
    parts.append(f"{label} #{len(checks)}={checks[-1]['result']}")
    # JSON quoting keeps commas and quotes in filenames unambiguous.
    for key, label in (("files", "файлы"), ("gaps", "пробелы в проверке")):
        values = item[key]
        entries = json.dumps(_folders(values) if summary and key == "files" else values, ensure_ascii=False)
        parts.append(f"{label if ru else key} ({len(values)})={entries}")
    return " | ".join(parts)


def render_pr(item: dict, language: str) -> str:
    """Return one public line. The report neither verifies facts nor grants approval."""
    if language not in ("en", "ru"):
        raise ValueError("Unsupported notice language")
    _validate(item)
    for summary in (False, True):
        lines = {lang: _format(item, lang, summary) for lang in ("en", "ru")}
        if all(len(line.encode("utf-8")) <= _LIMIT for line in lines.values()):
            break
    else:
        raise ValueError("PR notice exceeds panel limit")
    return lines[language]


def parse_pr(data: bytes) -> dict:
    """Accept a single bounded UTF-8 object that fits either display language."""
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError("Invalid PR notice input")
    try:
        item = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise ValueError("Invalid PR notice JSON") from None
    render_pr(item, "en")
    return item

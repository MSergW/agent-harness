"""Preview or validate GitHub Release notes from the checked-out revision."""

import argparse
import re
from pathlib import Path


# Inline links used by CHANGELOG.md, including labels like [`ah language`].
# Match code spans first so Markdown examples stay literal.
INLINE = re.compile(r"(?P<ticks>`+).+?(?P=ticks)|(?P<label>\[[^\]\n]+\])\((?P<path>[^\s()]+)\)")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")


def _links(line: str, base: str) -> str:
    def replace(match: re.Match) -> str:
        path = match["path"]
        if not path or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|[/#?]", path):
            return match[0]
        return f"{match['label']}({base}{path.removeprefix('./')})"

    return INLINE.sub(replace, line)


def release_notes(tag: str, root: Path, repository: str) -> str:
    """Return one nonempty release body, with file links pinned to its tag."""
    if not re.fullmatch(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", tag):
        raise ValueError("expected a vX.Y.Z tag")
    version = tag[1:]
    try:
        if (root / "VERSION").read_text(encoding="utf-8").strip() != version:
            raise ValueError(f"{tag} does not match VERSION")
        lines = (root / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise ValueError(f"cannot read release metadata: {error}") from error

    linked = re.compile(rf"\[{re.escape(version)}\]\([^)]+\) — [0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}")
    base = f"https://github.com/{repository}/blob/{tag}/"
    body = []
    found = active = False
    fence = ""
    for line in lines:
        if fence:
            if active:
                body.append(line)
            if re.fullmatch(rf" {{0,3}}{fence[0]}{{{len(fence)},}}[ \t]*", line):
                fence = ""
            continue
        if opening := FENCE.match(line):
            fence = opening[1]
        elif heading := re.match(r" {0,3}#{1,2}(?:[ \t]|$)", line):
            title = line[heading.end():].strip()
            active = heading[0].strip() == "##" and (title == version or bool(linked.fullmatch(title)))
            if active:
                if found:
                    raise ValueError(f"duplicate CHANGELOG.md section for {tag}")
                found = True
            continue
        if active:
            body.append(line if fence else _links(line, base))

    if active and fence:
        raise ValueError(f"unclosed code fence in CHANGELOG.md section for {tag}")
    notes = "\n".join(body).strip("\n")
    if not notes.strip():
        raise ValueError(f"missing or empty CHANGELOG.md section for {tag}")
    return notes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    args = parser.parse_args()
    try:
        print(release_notes(args.tag, Path(__file__).resolve().parents[1], "MSergW/agent-harness"))
    except ValueError as error:
        parser.error(str(error))

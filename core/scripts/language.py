"""Read the same optional language preferences for SessionStart and ah language."""
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

KEYS = ("reply", "notes", "steps")
MAX_BYTES = 16 * 1024


def valid_language(value):
    if not 1 <= len(value) <= 64:
        return False
    if re.fullmatch(r"[a-zA-Z]{2,8}(?:[-_][a-zA-Z0-9]{1,8})+", value):
        return True
    # Names can contain combining marks, e.g. हिन्दी.
    return all(word and word[0].isalpha() and
               all(c.isalpha() or unicodedata.category(c).startswith("M") for c in word)
               for word in re.split("[ -]", value))


def read_language():
    try:
        path = Path(os.environ.get("AGENT_LANGUAGE_FILE") or "~/.config/agent-harness/language").expanduser()
        if not path.is_file():
            return {}
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            return {}
        lines = data.decode("utf-8-sig", errors="replace").splitlines()
    except (OSError, RuntimeError, ValueError):
        return {}

    values = {}
    for line in lines:
        key, _, value = line.partition("#")[0].partition("=")
        key, value = key.strip(), value.strip()
        if key in KEYS and valid_language(value):
            values[key] = value
    return {key: values[key] for key in KEYS if key in values}


if __name__ == "__main__":
    if len(sys.argv) != 1:
        print("Usage: ah language", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(read_language(), ensure_ascii=False))

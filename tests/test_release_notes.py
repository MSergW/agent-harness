import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.release_notes import release_notes


class ReleaseNotesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "VERSION").write_text("1.2.0\n", encoding="utf-8")

    def notes(self, changelog, tag="v1.2.0"):
        (self.root / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
        return release_notes(tag, self.root, "owner/repo")

    def test_exact_section_with_tag_links(self):
        self.assertEqual(self.notes("""## [Unreleased](https://example.org/v1.2.0...main)
Future work
## [1.2.0](https://example.org/v1.2.0) — 2026-12-31

### New
- [`ah`](./docs/ah.md#use) and [credits](CREDITS.md).
- [web](https://example.org) [anchor](#new) [mail](mailto:a@example.org)

## 1.1.0
Older work
"""), """### New
- [`ah`](https://github.com/owner/repo/blob/v1.2.0/docs/ah.md#use) and [credits](https://github.com/owner/repo/blob/v1.2.0/CREDITS.md).
- [web](https://example.org) [anchor](#new) [mail](mailto:a@example.org)""")

    def test_plain_heading_and_literal_examples(self):
        example = """`[example](README.md)`
```markdown
## 1.2.0
[example](README.md)
```
~~~md
## Older
~~~
Done"""
        self.assertEqual(self.notes(f"## 1.2.0\n{example}\n## Older\nold"), example)

    def test_missing_empty_duplicate(self):
        for text in (
            "## [Unreleased](https://example.org/v1.2.0...main)\nfuture",
            "## 1.2.01\nother\n## 1.2.0-rc\npreview",
            "```\n## 1.2.0\nexample\n```",
            "## 1.2.0\n \t\n## 1.1.0\nolder",
            "## 1.2.0\n```sh\nexample\n## 1.1.0\nolder",
            "## 1.2.0\nfirst\n## [1.2.0](url) — 2026-01-01\nsecond",
        ):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "CHANGELOG"):
                self.notes(text)

    def test_tag_and_version(self):
        for tag in ("1.2.0", "v1.2.0-rc1", "v01.2.0", "v1.2.0\n", "v1.2", "v1x2x0"):
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "vX.Y.Z"):
                self.notes("## 1.2.0\nnew", tag)
        with self.assertRaisesRegex(ValueError, "VERSION"):
            self.notes("## 1.2.1\nnew", "v1.2.1")

    def test_isolated_preview(self):
        script = Path(__file__).resolve().parents[1] / "tools" / "release_notes.py"
        root = script.parents[1]
        tag = "v" + (root / "VERSION").read_text(encoding="utf-8").strip()
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-X", "utf8", str(script), tag],
            cwd=self.root, capture_output=True, encoding="utf-8", check=True,
        )
        self.assertEqual(result.stdout, release_notes(tag, root, "MSergW/agent-harness") + "\n")

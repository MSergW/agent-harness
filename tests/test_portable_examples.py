"""Exercise the archive checker with local synthetic solutions."""
from pathlib import Path
import tempfile
import unittest

from experiments.archive import check_edits, fixtures


class EditCheckerTests(unittest.TestCase):
    def solution(self, compatible, fixed=None):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        fixtures.prepare(root, compatible)
        app = root / "app"
        banner = fixtures.BANNER.replace("Лаксаво", "Ласкаво")
        greeter = fixtures.GREETER
        if compatible:
            banner = """if __package__:
    from .textutil import pad_center
else:
    from textutil import pad_center
""" + banner
            subtitle = 'pad_center("— команда bench", WIDTH)'
            greeter += """
if __package__:
    from .ledger import compact_words as badge
else:
    from ledger import compact_words as badge
"""
        else:
            subtitle = '"— команда bench".center(WIDTH)'
            greeter += '\ndef badge(text):\n    return " ".join(text.split())\n'
        banner = banner.replace(" + name", f' + {subtitle} + "\\n" + name')
        for module, code in [("banner", banner), ("greeter", greeter)]:
            if module == fixed:
                code = code.replace(" + name", ' + "Оля"')
            (app / f"{module}.py").write_text(code, encoding="utf-8")
        return root

    def test_valid_solutions(self):
        for compatible in (True, False):
            with self.subTest(compatible=compatible):
                check_edits.check(self.solution(compatible), compatible)

    def test_rejects_fixed_name(self):
        for module in ("banner", "greeter"):
            with self.subTest(module=module), self.assertRaisesRegex(AssertionError, "Li"):
                check_edits.check(self.solution(False, module), False)

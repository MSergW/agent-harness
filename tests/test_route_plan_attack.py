import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

ROUTE_PY = Path(__file__).resolve().parents[1] / "tools" / "route.py"
SPEC = importlib.util.spec_from_file_location("route_under_test", ROUTE_PY)
route_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(route_module)

# tier -> (plan_critics, judge)
ENABLED = {"light": (0, False), "standard": (1, False), "deep": (4, True)}
DISABLED = {tier: (0, False) for tier in ENABLED}


class PlanAttackRouteTest(unittest.TestCase):
    def setUp(self):
        root, home = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.addCleanup(home.cleanup)
        self.root, self.home = Path(root.name), Path(home.name)
        self.config = self.root / ".harness" / "features.toml"
        self.config.parent.mkdir()

    def check(self, value, effective, expected, warns=False):
        self.config.write_text(f'plan_attack = "{value}"\n', encoding="utf-8")
        for tier, (critics, judge) in expected.items():
            with self.subTest(value=value, tier=tier):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    result = route_module.route("claude", tier, self.root, self.home)
                self.assertEqual(result["features"], {"plan_attack": effective})
                self.assertEqual(result["plan_critics"], critics)
                self.assertIs(result["judge"], judge)
                if warns:
                    # Pin only the file and line, not the wording.
                    self.assertIn(f"{self.config}:1 ", stderr.getvalue())
                else:
                    self.assertEqual(stderr.getvalue(), "")

    def test_auto(self):
        self.check("auto", "auto", ENABLED)

    def test_manual(self):
        self.check("manual", "manual", ENABLED)

    def test_off(self):
        self.check("off", "off", DISABLED)

    def test_invalid_value_falls_back_to_manual_and_warns(self):
        self.check("sometimes", "manual", ENABLED, warns=True)


if __name__ == "__main__":
    unittest.main()

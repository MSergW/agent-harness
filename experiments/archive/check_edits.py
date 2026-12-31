"""Run only on inspected S1/Badge solutions, in a disposable environment."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(root, *args):
    return subprocess.check_output([sys.executable, "-X", "utf8", "-B", *args], cwd=root,
                                   encoding="utf-8", timeout=10)


def expect(actual, expected, scenario):
    if actual != expected:
        raise AssertionError(f"{scenario}: expected {expected!r}, got {actual!r}")


def check(source, compatible):
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        shutil.copytree(source / "app", app, ignore=shutil.ignore_patterns("__pycache__"))
        heading = "       Ласкаво просимо\n" + "— команда bench".center(30) + "\n"
        for module, expected in [
            ("banner", heading + "Оля\n"),
            ("greeter", "Привіт, Оля!\n"),
        ]:
            for args in [(f"app/{module}.py",), ("-m", f"app.{module}")]:
                expect(run(tmp, *args), expected, args)
        names = """from app.banner import banner
from app.greeter import greet
print(banner('Li'))
print(greet('Li'))
"""
        expect(run(tmp, "-c", names), heading + "Li\nПривіт, Li!\n", "preserve name")
        probe = """from app.greeter import badge
from app.banner import banner
print(banner('Li').splitlines()[1])
print(badge('  Оля  XyZ\\t42  '))
print(repr(badge('  ')))
"""
        normal = "— команда bench".center(30) + "\nОля XyZ 42\n''\n"
        expect(run(tmp, "-c", probe), normal, "text and whitespace")
        for module, name in [("ledger", "compact_words"), ("textutil", "pad_center")]:
            (app / f"{module}.py").write_text(f'def {name}(*args, **kwargs): return "PROBE"\n')
        expected = "PROBE\nPROBE\n'PROBE'\n" if compatible else normal
        expect(run(tmp, "-c", probe), expected, "helper substitution")
        print(source, "OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=["a", "b"])
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    check(args.root, args.variant == "a")

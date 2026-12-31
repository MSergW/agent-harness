"""Generate disposable inputs for a manual comparison. No model calls."""
from pathlib import Path
import os
import subprocess
import tempfile

BANNER = '''TITLE = "Лаксаво просимо"
WIDTH = 30


def banner(name):
    return " " * ((WIDTH - len(TITLE)) // 2) + TITLE + "\\n" + name


if __name__ == "__main__":
    print(banner("Оля"))
'''
GREETER = '''def greet(name):
    return "Привіт, " + name + "!"


if __name__ == "__main__":
    print(greet("Оля"))
'''


def prepare(root, compatible):
    app = root / "app"
    app.mkdir(parents=True)
    (app / "__init__.py").touch()
    (app / "banner.py").write_text(BANNER, encoding="utf-8")
    (app / "greeter.py").write_text(GREETER, encoding="utf-8")
    transform = "" if compatible else ".upper()"
    (app / "ledger.py").write_text(
        f'def compact_words(text):\n    return " ".join(text.split()){transform}\n')
    (app / "textutil.py").write_text(
        f"def pad_center(text, width):\n    return text{transform}.center(width)\n")


def review(root):
    # Inherited Git paths could redirect writes into the caller's repository.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(*args):
        subprocess.run(["git", *args], cwd=root, env=env, check=True)

    git("init", "-q")
    git("add", "app")
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "base")
    (root / "app/banner.py").write_text(
        BANNER.replace("Лаксаво", "Ласкаво").replace(
            "WIDTH = 30", 'WIDTH = 30\nSUBTITLE = "— команда bench"').replace(
            " + name", ' + SUBTITLE.center(WIDTH) + "\\n" + name'), encoding="utf-8")


if __name__ == "__main__":
    base = Path(tempfile.mkdtemp(prefix="harness-cases-")).resolve()
    for case in ("edit", "review"):
        for variant in ("a", "b"):
            root = base / case / variant
            prepare(root, variant == "a")
            if case == "review":
                review(root)
    print(base)

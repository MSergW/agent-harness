"""Portable subprocess fixtures. CI also exercises both native shell launchers."""
import os
from pathlib import Path
import sys

BIN = Path(__file__).resolve().parents[1] / "bin"


def ah_args(*args):
    if os.name == "nt":
        return [sys.executable, "-I", "-B", "-X", "utf8", str(BIN / "ah.py"), *args]
    return [str(BIN / "ah"), *args]


def test_env(env):
    result = dict(env)
    if os.name == "nt":
        for key in ("SYSTEMROOT", "COMSPEC", "PATHEXT", "TEMP", "TMP", "PATH", "WINDIR"):
            if key in os.environ:
                result.setdefault(key, os.environ[key])
        if "HOME" in result:
            result["USERPROFILE"] = result["HOME"]
        result["PYTHONUTF8"] = "1"
    return result


def directory_link(link, target):
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(Path(target).resolve()), str(link))
    else:
        Path(link).symlink_to(target, target_is_directory=True)


def file_link(link, target):
    import unittest
    try:
        Path(link).symlink_to(target)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            raise unittest.SkipTest("file symlinks require Windows privilege") from exc
        raise


def fake_provider(path, source):
    """Run the same offline provider fixture through a standard npm shim on Windows."""
    if os.name != "nt":
        path.write_text(source, encoding="utf-8")
        path.chmod(0o700)
        return
    import json
    script = path.with_suffix(".py")
    script.write_text(source, encoding="utf-8")
    args = [sys.executable, "-I", "-X", "utf8", str(script)]
    path.with_suffix(".js").write_text(
        f"const [python, ...args] = {json.dumps(args)};\n"
        "const child = require('child_process').spawnSync(python, "
        "[...args, ...process.argv.slice(2)], {stdio: 'inherit'});\n"
        "process.exit(child.status ?? 1);\n", encoding="utf-8")
    path.with_suffix(".cmd").write_text(
        f'@exit /b 99\n"%_prog%" "%dp0%\\{path.name}.js" %*\n', encoding="utf-8")

"""Resolve Windows tools without searching the working directory implicitly."""
import os
import re
from pathlib import Path


def windows_directories():
    paths = [Path(folder.strip('"')) for folder in os.get_exec_path()]
    return [path for path in paths if path.is_absolute()]


def windows_tool(name):
    for folder in windows_directories():
        path = folder / name
        if path.is_file():
            return str(path)
    raise FileNotFoundError(f"{name} missing from PATH")


def git_command():
    return windows_tool("git.exe") if os.name == "nt" else "git"


def windows_provider(provider):
    directories = windows_directories()
    # Never ask cmd.exe to reinterpret JSON, paths or model arguments.
    for directory in directories:
        native = directory / (provider + ".exe")
        if native.is_file():
            return [str(native)]
        shim = directory / (provider + ".cmd")
        if shim.is_file():
            entry = re.search(r'"(?:%dp0%[\\/]|%~dp0)([^"]+\.[cm]?js)"\s+%\*',
                              shim.read_text(encoding="utf-8"), re.I)
            if entry:
                script = directory / entry[1]
                for folder in (directory, *directories):
                    node = folder / "node.exe"
                    if node.is_file() and script.is_file():
                        return [str(node), str(script)]
            raise ValueError(f"expected a standard npm shim and node.exe for {provider}")
    raise ValueError(f"cannot find {provider}.exe or npm shim on PATH")

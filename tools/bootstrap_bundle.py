"""Package the recovery CLI with only its Python dependencies."""
from pathlib import Path
import zipfile

FILES = ("tools/bootstrap.py", "core/scripts/install.py", "core/scripts/links.py",
         "core/scripts/platform_io.py", "core/scripts/executables.py",
         "core/scripts/releases.py", "core/scripts/transaction.py")

# The CLI works with filesystem paths and can outlive replacement of a checkout.
MAIN = '''import runpy
import sys
import tempfile
import zipfile
from pathlib import Path

with tempfile.TemporaryDirectory() as directory:
    with zipfile.ZipFile(sys.argv[0]) as bundle:
        bundle.extractall(directory)
    runpy.run_path(str(Path(directory) / "tools/bootstrap.py"), run_name="__main__")
'''


def build(destination):
    root = Path(__file__).resolve().parents[1]
    with zipfile.ZipFile(destination, "w") as archive:
        archive.writestr(zipfile.ZipInfo("__main__.py"), MAIN)
        for name in FILES:
            archive.writestr(zipfile.ZipInfo(name), (root / name).read_bytes())

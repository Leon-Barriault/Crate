#!/usr/bin/env python3
"""Make the installers for Windows.

    python packaging/windows/build.py 64-bit
    python packaging/windows/build.py 32-bit
    python packaging/windows/build.py 64-bit --signed-uninstaller

First Crate and a Python of its own go into one folder. Then Inno Setup turns that
folder into one file. Both downloads have a fixed checksum: a different file stops
the build.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from crate import __version__  # noqa: E402

# The newest version of Python when a version of Crate is released. The checksums
# are on the page of that version on python.org.
PYTHON = "3.14.11"
PACKAGES = {
    "64-bit": ("amd64", "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"),
    "32-bit": ("win32", "f1543601436a99754e06c366269424551fe78fd204a17d08b159ff6e64ac0128"),
}
INNO = "Inno Setup 7/ISCC.exe"


def python_package(kind: str) -> bytes:
    """The Python that python.org makes for being part of another program."""
    name, checksum = PACKAGES[kind]
    address = f"https://www.python.org/ftp/python/{PYTHON}/python-{PYTHON}-embed-{name}.zip"
    with urllib.request.urlopen(address, timeout=120) as reply:
        data = reply.read()
    if hashlib.sha256(data).hexdigest() != checksum:
        raise SystemExit(f"This is not the file that was checked: {address}")
    return data


def assemble(package: bytes, folder: Path) -> None:
    """Crate and its Python, next to each other. Nothing else is needed to run it."""
    if folder.exists():
        shutil.rmtree(folder)
    python = folder / "python"
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        archive.extractall(python)  # the checksum says what is inside
    # The one file of that package that is meant to be changed: where this Python
    # looks for modules. It looks nowhere else, whatever is on the computer.
    (paths,) = python.glob("python*._pth")
    library = next(python.glob("python*.zip")).name
    paths.write_text(f"{library}\n.\n..\n", encoding="utf-8")

    shutil.copytree(
        ROOT / "crate", folder / "crate", ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
    )
    for name in ("Crate.pyw", "LICENSE"):
        shutil.copy2(ROOT / name, folder / name)


def compile_modules(folder: Path) -> None:
    """Prepare the modules now, so that nothing is written there later.

    What is written after the installation would be left behind by the removal.
    """
    subprocess.run(  # noqa: S603 - the Python that was just unpacked
        [folder / "python/python.exe", "-m", "compileall", "-q",
         "--invalidation-mode", "unchecked-hash", folder / "crate"],
        check=True,
    )  # fmt: skip


def find_inno(given: str | None) -> Path:
    places = [Path(given)] if given else []
    places += [
        Path(os.environ[name], *more, INNO)
        for name, more in (
            ("LOCALAPPDATA", ["Programs"]),
            ("PROGRAMFILES", []),
            ("PROGRAMW6432", []),
        )
        if name in os.environ
    ]
    for place in places:
        if place.is_file():
            return place
    raise SystemExit("Inno Setup 7 is not here. Install it, or say where: --inno C:/Inno/ISCC.exe")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("kind", choices=PACKAGES)
    parser.add_argument("--inno", help="where ISCC.exe is")
    parser.add_argument(
        "--signed-uninstaller",
        action="store_true",
        help="build with a signed uninstaller, or write the one that still needs a signature",
    )
    parser.add_argument(
        "--signed-uninstaller-from",
        help="the signed uninstaller to put back before the second build",
    )
    options = parser.parse_args()
    inno = find_inno(options.inno)
    folder = ROOT / "build" / options.kind
    assemble(python_package(options.kind), folder)
    compile_modules(folder)
    engines = ROOT / "build" / "uninstaller" / options.kind
    command = [
        inno, "/Qp", f"/DVersion={__version__}", f"/DKind={options.kind}", f"/DFolder={folder}",
        f"/O{ROOT / 'dist'}",
    ]  # fmt: skip
    if options.signed_uninstaller or options.signed_uninstaller_from:
        engines.mkdir(parents=True, exist_ok=True)
        if options.signed_uninstaller_from:
            engine = _waiting_for_signature(engines)
            if engine is None:
                raise SystemExit("There is no uninstaller waiting for this signature.")
            shutil.copy2(options.signed_uninstaller_from, engine)
        command += ["/DSignedUninstaller=yes", f"/DSignedUninstallerDir={engines}"]
    command.append(Path(__file__).with_name("crate.iss"))
    compiled = subprocess.run(command, check=False)  # noqa: S603 - Inno Setup, values from this file
    engine = _waiting_for_signature(engines) if options.signed_uninstaller else None
    if engine is not None and compiled.returncode == 2 and not options.signed_uninstaller_from:
        ready = ROOT / "dist" / f"Uninstaller-{options.kind}.exe"
        ready.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(engine, ready)
        print(f"{ready.relative_to(ROOT)}: sign this, then build again")
        return 0
    if compiled.returncode:
        raise SystemExit(compiled.returncode)
    (installer,) = (ROOT / "dist").glob(f"*{__version__}-{options.kind}.exe")
    print(f"{installer.relative_to(ROOT)}: {installer.stat().st_size / 2**20:.1f} MB")
    return 0


def _waiting_for_signature(folder: Path) -> Path | None:
    """The uninstaller Inno Setup wrote, when it is still waiting for a signature."""
    found = sorted(folder.glob("uninst-*.e32"))
    return found[0] if len(found) == 1 else None


if __name__ == "__main__":
    raise SystemExit(main())

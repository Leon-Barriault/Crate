"""The folder that the installer puts on a computer."""

import importlib.util
import io
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "windows" / "build.py"
spec = importlib.util.spec_from_file_location("build_installer", SCRIPT)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture
def package():
    """What python.org puts into its package, as far as it matters here."""
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w") as archive:
        for name in ("python.exe", "pythonw.exe", "python314.dll", "python314.zip"):
            archive.writestr(name, name)
        archive.writestr("python314._pth", "python314.zip\n.\n\n#import site\n")
    return memory.getvalue()


def test_crate_and_its_python_are_next_to_each_other(package, tmp_path):
    folder = tmp_path / "64-bit"
    (folder / "python").mkdir(parents=True)
    (folder / "python" / "left over").touch()
    builder.assemble(package, folder)
    assert sorted(p.name for p in folder.iterdir()) == ["Crate.pyw", "LICENSE", "crate", "python"]
    assert (folder / "crate" / "static" / "fonts" / "FIGTREE_LICENSE.txt").exists()
    assert not list(folder.rglob("*.pyc")) and not list(folder.rglob("__pycache__"))
    assert not (folder / "python" / "left over").exists()


def test_its_python_looks_for_crate_and_nowhere_else(package, tmp_path):
    builder.assemble(package, tmp_path / "x")
    paths = (tmp_path / "x" / "python" / "python314._pth").read_text(encoding="utf-8")
    assert paths.split() == ["python314.zip", ".", ".."]


def test_another_file_than_the_one_that_was_checked_stops_the_build(monkeypatch):
    monkeypatch.setattr(builder.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"evil"))
    with pytest.raises(SystemExit, match="not the file that was checked"):
        builder.python_package("64-bit")


def test_a_missing_inno_setup_is_explained(monkeypatch, tmp_path):
    for name in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMW6432"):
        monkeypatch.setenv(name, str(tmp_path))
    with pytest.raises(SystemExit, match="Inno Setup 7 is not here"):
        builder.find_inno(None)
    there = tmp_path / "Programs" / builder.INNO
    there.parent.mkdir(parents=True)
    there.touch()
    assert builder.find_inno(None) == there
    assert builder.find_inno(str(there)) == there


def test_one_uninstaller_can_wait_for_a_signature(tmp_path):
    assert builder._waiting_for_signature(tmp_path) is None
    engine = tmp_path / "uninst-7.1.1-abcd.e32"
    engine.touch()
    assert builder._waiting_for_signature(tmp_path) == engine
    (tmp_path / "uninst-7.1.1-efgh.e32").touch()
    assert builder._waiting_for_signature(tmp_path) is None

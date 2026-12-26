"""Which window Crate opens."""

import pytest

from crate.infrastructure import window

EDGE = r"Microsoft\Edge\Application\msedge.exe"
CHROME = r"Google\Chrome\Application\chrome.exe"


@pytest.fixture
def computer(tmp_path, monkeypatch):
    """A computer without a browser, and what is started on it."""
    started, pages = [], []
    monkeypatch.setattr(window.subprocess, "Popen", started.append)
    monkeypatch.setattr(window.webbrowser, "open", pages.append)
    for name in {folder for folder, _ in window.BROWSERS}:
        monkeypatch.setenv(name, str(tmp_path / name.strip(")").replace("(", "")))

    def install(folder, program):
        path = window.Path(window.os.environ[folder], program)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        return str(path)

    return install, started, pages


def test_edge_comes_first(computer):
    install, started, _ = computer
    install("PROGRAMFILES", CHROME)
    edge = install("PROGRAMFILES(X86)", EDGE)
    window.open_window("http://127.0.0.1:1/?key=x")
    assert started[0][:2] == [edge, "--app=http://127.0.0.1:1/?key=x"]


def test_a_32_bit_program_finds_a_64_bit_browser(computer):
    install, started, _ = computer
    chrome = install("PROGRAMW6432", CHROME)
    window.open_window("http://127.0.0.1:1/")
    assert started[0][0] == chrome


def test_any_browser_is_better_than_none(computer):
    _, started, pages = computer
    window.open_window("http://127.0.0.1:1/")
    assert (started, pages) == ([], ["http://127.0.0.1:1/"])


def test_a_check_can_do_without_windows(computer, monkeypatch):
    install, started, pages = computer
    install("PROGRAMFILES", EDGE)
    window.open_page("https://plex.example/")
    monkeypatch.setenv("CRATE_WINDOW", "none")
    window.open_page("https://plex.example/")
    window.open_window("http://127.0.0.1:1/")
    assert (started, pages) == ([], ["https://plex.example/"])

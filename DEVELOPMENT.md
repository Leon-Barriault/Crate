# Local Development and Testing

Python 3.12 or newer is all that is needed. Crate itself has no other
dependency. The tools below are for people who change the code.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
make install-dev
make verify
```

`make verify` runs lint, boundaries, parity and all Python tests:

| Command | What it checks |
|---|---|
| `make lint` | Lint rules and format, with the pinned version of ruff |
| `make arch` | Layers point inwards, no package beyond Python's own, no address on the internet in the page |
| `make i18n` | English and French have the same messages and the same guide sections |
| `make test-unit` | Rules, use cases with fakes, real files and tags |
| `make test-integration` | The whole app against a simulated Plex server and a folder that acts as a player |

`make check-app` drives the real page in Chromium. Install its tools once with
`make install-app-checks`. Pictures of the pages go to `artifacts/`.

On a computer without `make`, run the command behind the target. Each one is a
single line in the [Makefile](Makefile).

## Trying Crate without Plex and without a player

```bash
python scripts/demo.py
```

This starts Crate with invented albums and a folder in place of the player.

Crate reads the page once, when it starts. Start it again to see a change: it
replaces the one that is running.

Crate reads these variables. They exist for tests and for trying things out:

| Variable | Meaning |
|---|---|
| `CRATE_HOME` | Where settings, log and work files go. Default: `%LOCALAPPDATA%\Crate` |
| `CRATE_PLAYERS` | Folders that act as players, separated like `PATH` |
| `CRATE_CAPACITY` | How many bytes such a folder holds |
| `CRATE_PLEX_TV` | Another address in place of `https://plex.tv` |
| `CRATE_CONVERT` | `server` keeps Crate from using ffmpeg on this computer |
| `CRATE_WINDOW` | `none` starts Crate without opening a window |

## The installers

GitHub builds both on every pull request. They are at the bottom of the page of the
workflow "Installers", ready to download. To build one yourself, you need Windows and
[Inno Setup 7](https://jrsoftware.org/isdl.php):

```powershell
python packaging\windows\build.py 64-bit
```

The result is in `dist\`. `packaging\windows\check_installer.py` installs, opens,
updates and removes it. Run that only on a computer without Crate.

A tag asks SignPath Foundation to sign, and only when `SIGNPATH_API_TOKEN` and
the SignPath names are set on the repository. The uninstaller is signed first,
then the installer is built again around that signature, then the installer is
signed. Without those values the tag stays unsigned, and the checks stay green.
A pull request never signs. See
[docs/decisions/0007-signed-installers.md](docs/decisions/0007-signed-installers.md).

`packaging/windows/draw_background.py` draws the background again after a change to
the drawing of the player.

A newer Python means three changes: `PYTHON` and both checksums in `build.py`, and the
version in `.github/workflows/installers.yml`.

## The simulated Plex server

`tests/simulated_plex.py` repeats what is known about the real one, above all
where it surprises. When the real server turns out to behave differently, change
the simulation first, see the test fail, and then change the app.

## Writing a change

1. Read [AI-DLC.md](AI-DLC.md). A feature starts with an intent and Gate 1.
2. Branch from the current `main` ([BRANCHING.md](BRANCHING.md)).
3. Write the test first when the expected result is known.
4. Put the code in the layer where it belongs ([ARCHITECTURE.md](ARCHITECTURE.md)).
5. Change English and French together.
6. Add a line to [UNRELEASED.md](UNRELEASED.md).
7. Run `make verify`, then open a pull request into `main`.

## Definition of Done

- Every change keeps CI green: lint, architecture, tests on Linux and Windows,
  English and French parity, and the pages in a real browser.
- A feature has recorded Gate 1 before Construction, and Gate 2 before merge.
- Results are reported against each acceptance criterion.
- Short-lived branches are deleted after merge.
- A release passes [docs/release-readiness.md](docs/release-readiness.md) with
  the real server and the real player.
- Releases are tagged on `main` using semantic version tags such as `v1.0.0`.
- A red pipeline blocks the merge.

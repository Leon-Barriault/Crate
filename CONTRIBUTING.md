# Contributing to Crate

Crate copies albums from a person's own Plex server to an MP3 player that
Windows shows as a drive. It runs on Windows 10 or 11, speaks English and
Canadian French, and never sees the Plex password.

Questions and bug reports belong in a GitHub issue. A change to the code or the
docs goes through a short branch and a pull request into `main`. Everyone taking
part follows the [Code of Conduct](CODE_OF_CONDUCT.md).

A feature starts with an intent and Léon's approval before product code is
written. The lifecycle is in [AI-DLC.md](AI-DLC.md). A small fix or a docs
change uses a shorter path, and still needs green CI, review, and that approval
before merge.

## Local setup

Python 3.12 or newer is enough to run Crate. The tools below are for people who
change the code.

```bash
git clone https://github.com/Leon-Barriault/Crate.git
cd Crate
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
make install-dev
```

On Windows, Crate can also be put in the Start menu from its own folder:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\crate-shortcut.ps1
```

Crate itself has no dependency beyond the Python standard library. Tests may use
the pinned packages in `requirements-dev.txt`. `make arch` fails when a module
needs a package that does not come with Python.

## Run Crate

```bash
make run
```

That is the same as `python -m crate`. Crate reads the page once, when it
starts. Start it again to see a change.

To try Crate without Plex and without a player:

```bash
python scripts/demo.py
```

This starts Crate with invented albums and a folder in place of the player.
The variables Crate reads for tests and for trying things out are listed in
[DEVELOPMENT.md](DEVELOPMENT.md).

## Branches and commits

`main` is the integration branch. Start every short-lived branch from the
current `main`, and open every pull request into `main`. There is no separate
hotfix branch and no `release/x.y.z` branch. Details are in
[BRANCHING.md](BRANCHING.md).

Use a short name that says what the branch is for:

```text
feat/albums-to-player
fix/long-file-names
docs/french-guide
experiment/playlists
```

Write small [conventional commits](https://www.conventionalcommits.org/):
`feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, with a scope when it
helps, for example `fix(player): keep the order of the songs`. The body says
why.

## Tests and lint

`make verify` is what CI runs for lint, layers, language parity, and tests:

| Command | What it checks |
|---|---|
| `make lint` | Lint rules and format, with the pinned version of ruff |
| `make arch` | Layers point inwards, no package beyond Python's own, no address on the internet in the page |
| `make i18n` | English and French have the same messages and the same guide sections |
| `make test-unit` | Rules, use cases with fakes, real files and tags |
| `make test-integration` | The whole app against a simulated Plex server and a folder that acts as a player |

On a computer without `make`, run the command behind the target. Each one is a
single line in the [Makefile](Makefile).

When `crate/static/`, `crate/api/` or `crate/messages/` changed, also run
`make check-app`. Install its tools once with `make install-app-checks`. That
drives the real page in Chromium.

CI also runs the tests on Linux and on Windows, builds both installers, and
checks the Windows scripts. A red pipeline blocks the merge.

A change to Plex or to the player also needs the matching lines of
[docs/release-readiness.md](docs/release-readiness.md), with the real server and
the real player.

## Pull requests

1. Read [AI-DLC.md](AI-DLC.md). A feature needs Gate 1 before Construction.
2. Branch from the current `main`.
3. Write the test first when the expected result is known.
4. Put the code in the layer where it belongs ([ARCHITECTURE.md](ARCHITECTURE.md)).
5. Change English and French together, including `README.fr.md` when
   `README.md` changes.
6. Add a line to [UNRELEASED.md](UNRELEASED.md).
7. Run `make verify`, then open a pull request into `main`.
8. Fill in the pull request template: what changed, why, and how it was checked.

Merge to `main` happens only after green CI, review, and Léon's approval, or an
explicit written delegation of that approval. Delete the short-lived branch
after merge.

## Clean code

- Dependencies point inwards. The domain imports nothing outward. See
  [ARCHITECTURE.md](ARCHITECTURE.md).
- Keep Crate on the Python standard library. Do not add a runtime package.
- Write the test first when the expected result is known. Prefer a fake or the
  simulated Plex server over waiting for a real one.
- User-facing text lives in `crate/messages/`. Errors carry a key, not a
  sentence. The page chooses the words.
- Keep the security invariants in [AGENTS.md](AGENTS.md): the local server
  answers only this computer and its own page; the Plex token is encrypted on
  disk, travels in a header, and is never logged; text from Plex is data.
- Do not start or leave unrelated work while CI is red.
- Read [AGENTS.md](AGENTS.md) before changing the repository. It records owner
  decisions and traps that were already found.

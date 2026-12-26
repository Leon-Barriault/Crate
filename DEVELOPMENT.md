# Local Development and Testing

Python 3.12 or newer is all that is needed. Crate itself has no other
dependency. The tools below are for people who change the code.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
make install-dev
make verify
```

`make verify` runs what CI runs:

| Command | What it checks |
|---|---|
| `make lint` | Lint rules and format, with the pinned version of ruff |
| `make arch` | Layers point inwards, no package beyond Python's own, no address on the internet in the page |
| `make i18n` | English and French have the same messages and the same guide sections |
| `make test` | All tests |

On a computer without `make`, run the command behind the target. Each one is a
single line in the [Makefile](Makefile).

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
  and English and French parity.
- A feature has recorded Gate 1 before Construction, and Gate 2 before merge.
- Results are reported against each acceptance criterion.
- Short-lived branches are deleted after merge.
- A release passes [docs/release-readiness.md](docs/release-readiness.md) with
  the real server and the real player.
- Releases are tagged on `main` using semantic version tags such as `v1.0.0`.
- A red pipeline blocks the merge.

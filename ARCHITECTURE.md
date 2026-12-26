# Architecture

Crate uses clean-architecture layering:
dependencies point inwards, and the innermost layer knows nothing about disks,
networks, or Windows.

```
        ┌──────────────────────────────────────────┐
        │  api / static      (local HTTP, pages)   │  ← transport, rendering
        ├──────────────────────────────────────────┤
        │  application       (use cases)           │  ← orchestration
        ├──────────────────────────────────────────┤
        │  domain            (rules, entities)     │  ← no input, no output
        └──────────────────────────────────────────┘
                     ▲
        ┌────────────┴─────────────────────────────┐
        │  infrastructure    (adapters)            │  implements the ports
        └──────────────────────────────────────────┘
```

The rule that makes this real: **the domain imports nothing outward.** It is
enforced in CI (`architecture` job) and locally with `make arch`, so the
boundary cannot erode quietly.

## Layers

| Path | Responsibility | May import |
|------|----------------|------------|
| `crate/domain/` | Albums and songs, file names for simple players, what to convert, the record of what is on the player, error types | standard library without disk, network, threads |
| `crate/ports.py` | What the use cases need from the outside world | domain |
| `crate/application/` | Signing in, browsing, looking after the player, the copy queue | domain, ports |
| `crate/infrastructure/` | Plex, Windows drives, files on the player, tags and covers, settings, the window | domain, ports, standard library |
| `crate/api/` | The local server: checks who is asking, calls a use case, translates errors | domain, ports, application |
| `crate/static/` | The page. Plain HTML, CSS, and JavaScript modules, served by Crate | nothing from the internet |
| `crate/messages/` | English and Canadian French | |
| `crate/factory.py` | Composition root: chooses the adapters and wires them together | everything |
| `packaging/windows/` | The installers. They put `crate/` and a Python of its own on a computer, and change neither | |

`make arch` also fails when a module needs a package that does not come with
Python, or when a page refers to an address on the internet.

## Why it is shaped this way

- **The rules are free of the outside world**, so they are tested without a
  server, a player, or Windows.
- **Use cases depend on ports.** An unplugged player or a full disk is one line
  in a test, not an accident to wait for.
- **The API layer is thin.** It reads the request, calls a use case, and answers.
- **Errors carry a key, not a sentence.** The page chooses the words, in the
  language of the moment.

## Testing strategy

| Suite | Location | Speed | What it proves |
|-------|----------|-------|----------------|
| Domain | `tests/unit/domain/` | instant | Rules in isolation |
| Application | `tests/unit/application/` | instant | Orchestration, via fakes |
| Infrastructure | `tests/unit/infrastructure/` | fast | Real files, real tags |
| Guards | `tests/unit/scripts/` | instant | The checks catch what they are for |
| Integration | `tests/integration/` | fast | The whole app against a simulated Plex server and a simulated player |
| Pages | `scripts/check_app.py` | slower | The real page in Chromium, in both languages |
| Installers | `packaging/windows/check_installer.py` | slower, on GitHub | Install, open, copy, update and remove on a Windows that has never seen Crate |

Run the first five with `make verify`, and the pages with `make check-app`. The
installers are checked on every pull request.

# Plain Python and a local page

Status: accepted.
Date: 2026-12-26.
Part of the plan that Léon approved at Gate 1.

## Context

Crate has to run on Léon's Windows laptop, look like Plexamp, talk to a server,
and write to a USB drive. The laptop has Python. It is a company computer, where
unknown programs can be stopped by the virus protection.

## Decision

1. Crate runs on the Python standard library. It has no runtime dependency.
2. The interface is a page in plain HTML, CSS and JavaScript, shown in an Edge or
   Chrome window without tabs. Crate serves it on `127.0.0.1`.
3. The local server needs a key that only the launcher knows, checks the `Host`
   and `Origin` headers, and forbids the page to load anything from elsewhere.
4. Crate ends by itself when its window is closed and nothing is being copied.

## Why not something else

- **Electron or Tauri**: a hundred megabytes, or a build chain, for one window.
- **A packaged .exe**: unsigned programs are what virus protection distrusts, and
  each change would need a new build. (Since [0006](0006-windows-installers.md) there
  is an installer. It carries the Python of python.org unchanged, not an .exe of
  Crate.)
- **A native toolkit**: covers, colour washes and animations are what a browser
  engine is good at.

## Consequences

- "Install" is a copy of the folder and a shortcut.
- An update is `git pull`.
- `make arch` fails when a module needs a package that does not come with Python.
- Tests may use packages. They are pinned in `requirements-dev.txt`.

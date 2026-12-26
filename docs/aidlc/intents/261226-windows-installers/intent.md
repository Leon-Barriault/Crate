# Intent: Windows installers

- Date: 2026-12-26
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Crate runs from a folder with its code, and it needs Python on the computer. That
is fine on Léon's laptop. Nobody else in the house could install it that way.

## Users

Anyone with a Plex server, an MP3 player and a Windows computer, who has never
heard of Python. Léon, who wants to send them a link.

## Outcome

Download one file and open it. Crate is in the Start menu. It can be removed like
any other app.

## In scope

- One installer for 64-bit Windows, and one for 32-bit Windows 10.
- Each brings its own Python. Nothing else has to be installed, and no
  administrator is needed.
- English and French, following the language of Windows.
- An update is the newer installer on top of the older one. A Crate that is open
  makes room, unless it is copying.
- Removing Crate asks whether to forget the Plex sign-in too. It never touches the
  player.
- GitHub builds and tests both on every pull request, and publishes them with each
  version that Léon releases.

## Out of scope

- A signature, for now. Windows shows a warning the first time.
- Updates by itself.
- The Microsoft Store, an edition for ARM, and an installation for all users.

## Constraints

- The constraints of the first version stay in force.
- Python comes from python.org, with a fixed checksum, and its files are not
  changed. Their own signatures stay valid.
- The installers are built on GitHub from the code in `main`, never on someone's
  computer. Nothing secret is inside.
- English and French change together.

## What was checked before writing this plan

- **Python publishes a package for exactly this**, in both kinds. Version 3.14.11 is
  from December 8, 2026: 12.1 MB for 64-bit and 10.7 MB for 32-bit
  ([files](https://www.python.org/downloads/release/python-31411/),
  [what it is for](https://docs.python.org/3.15/using/windows.html)).
- **Inno Setup 7.1.1 makes both kinds of installer**
  ([downloads](https://jrsoftware.org/isdl.php)). It is free here. Companies are
  asked to buy a licence.
- **GitHub can run every test with 32-bit Python**, on 64-bit Windows.
- **Windows 11 exists only in 64-bit.** The 32-bit installer is for old
  computers with Windows 10.
- **A free signature is not certain.** SignPath Foundation wants a project that is
  already released and has a reputation, and it may say no
  ([conditions](https://signpath.org/terms)). That is for after the first version.
- **Not checked yet:** a computer that really is 32-bit. GitHub does not offer one.

## What it costs

- Crate becomes responsible for the Python it brings. When Python fixes a security
  problem, Crate needs a new version. Today that comes with Python itself.
- Each version is built and tested twice.

## Questions, for Gate 1

1. **Both kinds.** Léon asked for both (2026-12-26, 11:09).
2. **No signature in the first version.** Proposed: publish without one, say so in
   the README, and apply for a free one afterwards.

## Specialist notes

### Product and UX

- The installer asks nothing that it can decide by itself: one page, one button.
- The 32-bit installer works everywhere. The README still offers the 64-bit one
  first, because that is nearly every computer.

### Security

- It installs for one user, in that user's own folder. It cannot change Windows.
- Each file that is downloaded for the build has a fixed checksum. A different file
  stops the build.
- Only the workflow for versions may publish, and only from a tag on `main`.

### Architecture and code quality

- The app stays the same. The installer is a script and a folder of files, so
  running Crate from its code keeps working.
- What ends up on the computer is tested there: install, open, update, remove.

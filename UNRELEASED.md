# Unreleased

Work merged to `main` and not yet tagged.
Keep this file in [Keep a Changelog](https://keepachangelog.com/) form.
Move a version section into [CHANGELOG.md](CHANGELOG.md) when `vX.Y.Z` is
tagged on `main`, then leave a fresh `Unreleased` heading behind.

## Unreleased

### Added

- Sign in with Plex once. Crate finds the server at its best address and shows the
  albums, and still finds it at home when the internet is down.
- Browse by cover, sort, and search albums, artists and songs without accents.
- Copy an album or a song to the player, with its names and a small cover. The
  original files are the default. MP3 at 320 or 192 kbps is a setting.
- See everything on the player with its size, also what Crate did not copy. Remove
  an album or a single song, and eject.
- Delete songs that Crate did not copy, one by one or by folder. Crate asks each
  time, because they are gone for good.
- A copy goes on after the player was unplugged. Half a song never stays behind.
- English and Canadian French, on the page and in the guides.
- Opening Crate again brings back the one that is running. After an update, the newer
  one takes its place.
- `make check-app`: the pages in a real browser, with the keyboard, at 360 pixels,
  with 5,000 albums, and with names that try to be code.
- Installers for 64-bit and 32-bit Windows. They bring their own Python and need no
  administrator. An update keeps the sign-in, and a Crate that is copying is left
  alone.
- A tag on `main` publishes both installers with their notes and checksums.
- For running Crate from its code: a Start menu shortcut,
  `scripts/windows/crate-shortcut.ps1`.
- Development guidelines, with the checks that enforce them: lint, architecture
  boundaries, English and French parity, unit and integration tests, and a
  dependency audit.
- The approved plan for the first version, in `docs/aidlc/intents/`.

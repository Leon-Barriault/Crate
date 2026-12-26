# Crate

Crate copies albums from your own Plex server to an MP3 player that you plug
into your computer. Pick an album, press one button, and it plays on the player:
in the right order, with its names and its cover.

**Français (Canada)** : [README.fr.md](README.fr.md)

![Album covers on the left. On the right, an orange MP3 player hangs from its cable, and its display shows the album being copied](docs/images/library-en.jpg)

## What you need

- Windows 10 or 11, with [Python](https://www.python.org/downloads/) 3.12 or
  newer. Nothing else has to be installed.
- A Plex server with a music library.
- An MP3 player that Windows shows as a drive.

## Install

1. Get the code: `git clone https://github.com/Leon-Barriault/Crate.git`, or
   **Code**, **Download ZIP** on GitHub.
2. In that folder, run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\windows\crate-shortcut.ps1
   ```

3. Open **Crate** from the Start menu.

The [guide](docs/user/en/guide.md) explains the rest in plain words.

To update, run `git pull` in that folder and open Crate again.

## What it does

- Signs in to Plex once, and finds your server by itself.
- Shows your albums and artists by cover, and searches albums, artists and songs.
- Copies an album or one song: press the button, or drag the cover onto the
  player.
- Keeps the original files, FLAC included. A setting turns them into MP3.
- Shows everything on the player and the room it takes, and removes albums or
  single songs.
- Goes on by itself when the player was unplugged in the middle of an album.
- Speaks English and Canadian French.

![An album page in the colours of its cover, with one round button to copy it](docs/images/album-en.jpg)

## What it does not do

It does not play music, copy playlists, or keep the player in sync by itself.
Players that Windows does not show as a drive (MTP) are not supported.

## Your account and your files

- You sign in on Plex's own page. Crate never sees your password.
- The key that Plex gives to Crate is encrypted for your Windows account.
- Crate talks to Plex and to your server, and to nobody else.
- Crate deletes only songs that Crate copied. Everything else on the player
  stays.

## How this project works

Crate follows the development guidelines of
[Kids Galaxy Projector](https://github.com/Leon-Barriault/kids-galaxy-projector).

| Document | What it holds |
|---|---|
| [AI-DLC.md](AI-DLC.md) | The lifecycle: plan, ask, approve, build, and Léon's gates |
| [BRANCHING.md](BRANCHING.md) | Short branches, pull requests into `main`, release tags |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The layers, and the check that keeps them apart |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Working on the code, and the Definition of Done |
| [AGENTS.md](AGENTS.md) | What an AI agent must read before changing anything |
| [docs/decisions/](docs/decisions/) | Lasting decisions and their reasons |
| [UNRELEASED.md](UNRELEASED.md), [CHANGELOG.md](CHANGELOG.md) | What changed |

## Licence

[MIT](LICENSE). The typeface is [Figtree](crate/static/fonts/FIGTREE_LICENSE.txt),
under the SIL Open Font License. The look is inspired by Plexamp. The name, the
icon and the drawings are Crate's own, and the albums in the pictures are
invented. Crate is not made by or affiliated with Plex.

# Crate

Crate copies albums from your own Plex server to an MP3 player that you plug
into your computer. Pick an album, press one button, and it plays on the player:
in the right order, with its names and its cover.

**Français (Canada)** : [README.fr.md](README.fr.md)

![Album covers on the left. On the right, an orange MP3 player hangs from its cable, and its display shows the album being copied](docs/images/library-en.jpg)

## What you need

- A computer with Windows 10 or 11.
- A Plex server with a music library.
- An MP3 player that Windows shows as a drive.

## Install

1. Download the installer from the
   [Releases page](https://github.com/Leon-Barriault/Crate/releases). The one that
   ends with **64-bit** is for nearly every computer. The other one is for an old
   computer with 32-bit Windows 10.
2. Open it, and press **Install**. It needs no administrator and nothing else.
3. Crate opens. From now on it is in the Start menu.

Windows may say that it protected your PC, because Crate 0.1.0 is not signed. Choose
**More info**, then **Run anyway**. Where Smart App Control is turned on, Windows
offers no such choice, and that version cannot be used there.

A later version is meant to be signed. The publisher Windows shows will be
**SignPath Foundation**. While that signature is new, Windows may still warn.
Download Crate only from its own page on GitHub.

To update, open a newer installer. To remove Crate, use the list of installed apps in
the settings of Windows. The [guide](docs/user/en/guide.md) explains the rest in plain
words.

### From the code

With [Python](https://www.python.org/downloads/) 3.12 or newer, Crate also runs from
its own folder:

```powershell
git clone https://github.com/Leon-Barriault/Crate.git
cd Crate
powershell -ExecutionPolicy Bypass -File scripts\windows\crate-shortcut.ps1
```

This puts Crate in the Start menu. To update, run `git pull` and open Crate again.

## What it does

- Signs in to Plex once, and finds your server by itself.
- Shows your albums and artists by cover, and searches albums, artists and songs.
- Copies an album or one song: press the button, or drag the cover onto the
  player.
- Keeps the original files, FLAC included. A setting turns them into MP3.
- Copies timed lyrics as a `.lrc` file next to each song. A setting turns that off.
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
- By itself, Crate touches only the songs it copied. Another song is deleted only
  when you press its bin and confirm.

## How this project works

These documents say how Crate is planned, built and released.

| Document | What it holds |
|---|---|
| [AI-DLC.md](AI-DLC.md) | The lifecycle: plan, ask, approve, build, and Léon's gates |
| [BRANCHING.md](BRANCHING.md) | Short branches, pull requests into `main`, release tags |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The layers, and the check that keeps them apart |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Working on the code, and the Definition of Done |
| [AGENTS.md](AGENTS.md) | What an AI agent must read before changing anything |
| [docs/decisions/](docs/decisions/) | Lasting decisions and their reasons |
| [UNRELEASED.md](UNRELEASED.md), [CHANGELOG.md](CHANGELOG.md) | What changed |

## Code signing policy

Free code signing is provided by SignPath.io, and the certificate is provided by
SignPath Foundation.

- Committers and reviewers: [Léon Barriault](https://github.com/Leon-Barriault)
- Approvers: [Léon Barriault](https://github.com/Leon-Barriault)

This program will not transfer any information to other networked systems unless
specifically requested by the user or the person installing or operating it.
Crate talks to Plex and to the server you name, when you use it. The
[privacy note](SECURITY.md) says what stays on the computer.

Only a tag on `main` is signed, and only after that signing request is approved.
The builds of a pull request are not signed.

The installers of 0.1.0 are not signed yet. SignPath Foundation has not accepted
the project, and a signature starts only after that.

## Community

Questions, bugs, and ideas belong in a GitHub issue. Read
[CONTRIBUTING.md](CONTRIBUTING.md) before a pull request. Everyone taking part
follows the [Code of Conduct](CODE_OF_CONDUCT.md). Report a security problem in
private, as [SECURITY.md](SECURITY.md) describes.

## Licence

[MIT](LICENSE). The typeface is [Figtree](crate/static/fonts/FIGTREE_LICENSE.txt),
under the SIL Open Font License. The look is inspired by Plexamp. The name, the
icon and the drawings are Crate's own, and the albums in the pictures are
invented. Crate is not made by or affiliated with Plex.

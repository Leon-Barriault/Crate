# Intent: albums from Plex on the MP3 player

- Date: 2026-12-26
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Léon's music lives on a Plex server at home. An MP3 player only reads files.
Plexamp can download an album, but the download stays inside Plexamp. Getting
one album onto the player today means finding its files on the server,
converting the lossless ones, copying them in the right order, and repairing
names and covers by hand.

The proposed screens are [at the end of this page](#screens).

## Users

Léon, at his Windows laptop, with the MP3 player plugged in. Anyone in the house
who wants their music on it.

## Outcome

Pick an album. It is on the player, in the right order, with its names and its
cover, and it plays from the first to the last second.

## In scope

- Sign in with Plex once. Crate finds the server and shows the music.
- Browse albums and artists, and search albums, artists and songs.
- Copy an album, or one song, to the player.
- Keep the original files, FLAC included. A setting turns them into MP3.
- Show what is on the player and how much room is left, and remove an album.
- A dark, cover-driven look inspired by Plexamp, with its own name, icon and
  drawings.
- English and Canadian French.

## Out of scope

- Playing music.
- Playlists. They are the natural next intent.
- Keeping the player in sync by itself.
- Phones and players that do not appear as a drive in Windows (MTP).
- An installer, and macOS or Linux as supported systems.

## Constraints

- Crate runs on the laptop and answers only to the laptop.
- The Plex password is never seen by Crate. The access token is encrypted for
  the Windows user, and is never in Git or in a log.
- The page loads nothing from the internet. Fonts and pictures are in the
  repository.
- Python is the only thing the laptop needs. Nothing else has to be installed.
- Crate only ever deletes files that Crate itself put on the player.
- English and French change together.

## What was checked before writing this plan

- **The server answers from the laptop.** Plex Media Server 1.43.6, on the home
  network.
- **The player is an ordinary drive.** `F:`, FAT32, 62 GB, with a `Music`
  folder. No special driver is needed.
- **Python is on the laptop**, 3.12 and 3.13.
- **Plexamp was opened and looked at**: near-black pages, colours taken from
  each cover, thin lines, one round action.
- **Plex can convert to MP3 itself**, but refuses unless a decision is asked for
  first and the request names an MP3 target.
- **Plex removes the tags from an MP3 file it sends.** Crate has to write names
  and covers itself, always.
- Sources: [Plex's API reference](https://developer.plex.tv/pms/),
  [python-plexapi](https://github.com/pushingkarmaorg/python-plexapi),
  [dart_plex](https://github.com/ales-drnz/dart_plex),
  [techo5-plex](https://github.com/HuskerMinion/techo5-plex).
- **Not checked yet:** a real copy, from the real server to the real player.
  It needs Léon's sign-in. It is the release check.

## Questions, answered by Léon at Gate 1

1. **What lands on the player.** The albums looked at are FLAC. Proposed: MP3 at
   320 kbps. **Decision: the original files**, with a setting that turns them
   into MP3. The release check has to show that the player reads FLAC.
2. **Licence.** The repository is public. Proposed: the same non-commercial
   licence as Kids Galaxy. **Decision: MIT.**

## Specialist notes

### Product and UX

- One colour has one meaning. Marigold is the player, and whatever goes to it.
- The player is drawn on the screen, hanging from its cable. Its display shows
  the album that is being copied.
- Simple players list songs in the order they were written. Songs are written
  one at a time, in album order, straight under their final name.
- Simple players often cannot show a large or a progressive cover. Covers are
  small JPEG pictures inside each song. No loose picture files, because the
  player would list them as photos.

### Security

- The local page needs a key that only the launcher knows, and the server checks
  the address the page was opened with. Another web page cannot use it.
- The token travels in a header and never in an address, so it cannot end up in
  a log or in the browser's history.
- Before a token is sent to an address, that address must identify itself as the
  expected server.
- Names from Plex are shown as text, never as page code.
- Every path on the player is built from cleaned names and checked to stay
  inside the music folder.

### Architecture and code quality

- The same layers as Kids Galaxy: domain, application, ports, infrastructure,
  API, and one composition root. `make arch` enforces them.
- Standard library only at run time. Test tools are development dependencies.

## Screens

These are drawings: no code exists for them yet. The albums are invented.

| The music and the player | An album |
|---|---|
| ![Album covers on the left. On the right an orange MP3 player hangs from its cable and its display shows the album being copied](screens/library.jpg) | ![An album page tinted with the colours of its cover, with one round button to copy it to the player](screens/album.jpg) |

| First time | Small window |
|---|---|
| ![One sentence, one button to sign in with Plex, and the player](screens/sign-in.jpg) | ![The same covers in a narrow window, with the player as a bar at the bottom](screens/narrow-window.jpg) |

# Bolt plan

Intent: 270102-playlists
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 to U6 | 3 | `feat/playlists-to-player` | Unit and integration tests; a simulated Plex server that lists playlists and pages them; a simulated player; the pages in a real browser, in both languages |

Sizes are building time. They do not include CI, or Léon's checks with the real
player.

One Bolt, because a list of playlists that cannot be copied is not yet useful.
The first thing worth showing is a playlist that plays in order.

Construction starts only after Gate 1. The branch name above is the product
branch. The plan itself lives on its own short branch until Léon decides.

## Bolt B1

### Goal

A playlist goes from Plex to the player with one button, and plays in playlist
order.

### Acceptance criteria covered

1. Stories 1 to 4, all criteria, with the answers Léon recorded at Gate 1.

### Verification commands

```bash
make verify
make check-app
```

`make verify` runs lint, architecture boundaries, English and French parity, and
both test suites. `make check-app` drives the real page in Chromium against the
simulated server and player.

The simulated server repeats what is known about playlists: `/playlists` and
`/playlists/<id>/items` send 20 items unless asked for more, a smart playlist is
marked as such, a song may appear twice, and a picture lives under
`/playlists/`.

Named tests, before coding:

- Domain: playlist folder names, `01 Artist - Title`, two copies of the same
  song, the `.m3u8` text, playlist keys that cannot collide with album keys, a
  record with and without playlists.
- Application: copy, skip songs already in the playlist folder, no room, cancel,
  unplug and resume, one failed song, copy again after the list changed, remove
  a playlist without touching album copies.
- Infrastructure: Plex paging, picture path refused when it is neither
  `/library/` nor a playlist composite, files written and removed on a real
  folder.
- Integration: the whole app copies a playlist to the simulated player, and
  still copies an album.
- Pages: the tab, the playlist page, search, copy, remove, French, keyboard,
  360 pixels wide.

The release check gains lines for a real playlist, on the real player.

### Demo for Léon

On the laptop: open Playlists, press one button, unplug the player, and play
the folder. If the player has a playlist menu, open `Playlist.m3u8` as well.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.

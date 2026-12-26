# Bolt plan

Intent: 261226-albums-to-player
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 to U7 | 2 | `feat/albums-to-player` | Unit and integration tests; a simulated Plex server that behaves like the real one; a simulated player; the pages in a real browser, in both languages |
| B2 | U1, U3, U6 | 0.5 | `feat/remove-other-songs` | Unit and integration tests, also for what must be refused; the page in a real browser, in both languages |

Sizes are building time. They do not include CI, or Léon's checks with the real
player.

One Bolt, because no unit is useful to Léon alone. The first thing worth showing
is an album that plays.

## Bolt B1

### Goal

An album goes from Plex to the player with one button.

### Acceptance criteria covered

1. Stories 1 to 5, all criteria

### Verification commands

```bash
make verify
make check-app
```

`make verify` runs lint, architecture boundaries, English and French parity, and
both test suites. `make check-app` drives the real page in Chromium against the
simulated server and player.

The simulated server repeats what was learned about the real one: it refuses a
conversion without a decision, removes the tags from MP3 files, sends 20 songs
unless asked for more, and can be told to hang up in the middle of a file.

### Demo for Léon

On the laptop: sign in, press one button, unplug the player, and listen.

## Bolt B2

### Goal

A song that Crate did not copy can be deleted from the player too.

### Acceptance criteria covered

1. Story 4, criteria 9 and 10

### Verification commands

```bash
make verify
make check-app
```

### Demo for Léon

On the laptop: open the page of the player, and delete a song that was there
before Crate.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.

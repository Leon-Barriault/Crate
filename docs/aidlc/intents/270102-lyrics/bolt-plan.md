# Bolt plan

Intent: 270102-lyrics
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 to U5 | 2 | `feat/lyrics-to-player` | Unit and integration tests; simulated Plex lyrics; simulated player; the settings page in a real browser, in both languages |

Sizes are building time. They do not include CI, or Léon's checks with the real
player.

One Bolt, because lyrics without the setting, or without removal, would leave
the player in a state Léon cannot tidy from Crate.

Construction starts only after Gate 1. The branch name above is the product
branch. This inception lives on its own docs branch.

## Bolt B1

### Goal

A copied song that Plex has timed lyrics for also has a `.lrc` file of the same
name on the player. A setting turns that off. Turning it on later adds missing
lyrics files. Removing the song takes Crate's lyrics file with it.

### Acceptance criteria covered

1. Stories 1 to 4, all criteria, with Gate 1's answers written into the stories
   before coding.

### Verification commands

```bash
make verify
make check-app
```

`make verify` runs lint, architecture boundaries, English and French parity, and
both test suites. `make check-app` drives the real page in Chromium, including
the settings, in both languages.

The simulated server gains lyric streams. It repeats what the real server does:
where streams appear, which key to fetch, and which body comes back. When the
real server differs, the simulation changes first.

A change to Plex or to the player also needs the matching lines of
`docs/release-readiness.md`, with the real ones, before a release.

### Demo for Léon

On the laptop: copy a song that Plex has timed lyrics for, look at the `.lrc`
file on the player, try the player, turn lyrics off and on, then remove the
song and see the lyrics file gone.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification commands before coding starts.

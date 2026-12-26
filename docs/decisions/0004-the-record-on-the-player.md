# The record on the player

Status: accepted.
Date: 2026-12-26.
Part of the plan that Léon approved at Gate 1.

## Context

Crate must know what it put on a player: to skip songs that are there, to mark
albums, and to delete only its own files. A player can be unplugged at any moment,
and used on more than one computer.

## Decision

1. The record is a small file on the player: `Music/.crate.json`.
2. Before a song is written, its path is written down as unfinished. If the player
   is pulled out, the half song is known to be Crate's, and it is removed when the
   player is back.
3. Only paths in the record are ever deleted. A path that leads out of the music
   folder is ignored when the record is read, and refused when it is used.
   [0005](0005-songs-that-crate-did-not-copy.md) adds what a person may ask for.
4. A file that is not in the record is never overwritten. The new song gets a
   number.
5. Songs are written one after the other, under their final name. Renaming could
   change their place in the folder, and simple players play in that order.

## Consequences

- A record that is lost costs a second copy of the album, never someone's files.
- Two small writes per song. On a slow player this is a few hundredths of a
  second.

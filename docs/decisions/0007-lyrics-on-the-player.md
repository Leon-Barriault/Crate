# Timed lyrics go next to the song as a .lrc file

Status: accepted.
Date: 2027-01-02.
Owner decision: Léon.

## Context

Many cheap players show lyrics when a `.lrc` file sits next to a song and has
the same name. Plex can already hand those lyrics to a client of the user's
server: local sidecar files, and LyricFind lyrics when the account has Plex
Pass. Lyrics inside the song file are not something Plex exposes.

## Decision

1. Copy lyrics is on by default. A setting turns it off.
2. Crate asks only the user's Plex server. It uses local streams and LyricFind
   streams that Plex already has. It calls no other lyrics service.
3. The player gets a sidecar `.lrc` file only. Lyrics are not embedded in the
   song.
4. When Plex only has plain, unsynced lyrics, Crate writes no `.lrc` file.
5. When the setting is turned on later, Crate adds missing `.lrc` files for
   songs already on the player, without copying those songs again.
6. A lyrics file Crate wrote leaves with the last song that needs its name.

## Consequences

- A song without timed lyrics looks as it did before.
- Léon's player shows a `.lrc` next to a song. The release check still has to
  see that with the installed version.

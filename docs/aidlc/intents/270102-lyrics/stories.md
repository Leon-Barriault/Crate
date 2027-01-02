# Stories

Intent: 270102-lyrics

## Story 1: lyrics go with the song

As someone who reads lyrics on the player
I can copy an album as today
so that each song that Plex has timed lyrics for also has a `.lrc` file of the
same name next to it.

### Acceptance criteria

1. With the setting on, a copied song whose Plex track has a timed lyric stream
   gets `same-name.lrc` in the same folder, UTF-8, with the timed lines Plex
   sent. Local streams and LyricFind streams both count.
2. The lyrics file uses the name Crate gave the song on the player, including
   the track number, the disc, and the artist on a compilation.
3. When Plex has only plain, unsynced lyrics, no `.lrc` file is written.
4. When Plex has no lyrics, the song is copied and no lyrics file is written.
5. When fetching lyrics fails, the song is still copied. The page does not treat
   the song as missing.
6. Lyrics files count toward the room needed. An album that would fit without
   them, and not with them, is refused the same way as today.
7. A lyrics file is written only after its song is complete. Cancel, or an
   unplugged player, leaves no half lyrics file that Crate cannot name.
8. A lyrics file that was already on the player under that name, and that Crate
   did not write, is not overwritten. The song still copies.
9. The token stays in a header. A stream key that is not `/library/streams/…`
   is ignored.
10. When a song is already on the player and lyrics are on, copying again adds
    a missing `.lrc` without copying the song again.

### English and French copy

- None on the album page. Failures of lyrics stay silent, as a missing cover
  does today.

## Story 2: a setting turns lyrics off

As the owner of the player
I can turn lyrics off in the settings
so that Crate copies songs only, as it does today.

### Acceptance criteria

1. The settings show the choice in English and in Canadian French.
2. The choice is remembered after Crate is closed and opened.
3. With the setting off, copying writes no lyrics file.
4. Turning the setting off leaves lyrics files already on the player.
5. The first value is on.
6. Turning the setting on adds missing `.lrc` files for songs Crate already
   copied, without copying those songs again.

### English and French copy

- Setting title, the two choices, and the note under them.
- English: **Copy lyrics** / **On** / **Off**. Note: "When Plex has timed
  lyrics, Crate writes a .lrc file next to each song. Many players show those
  lyrics."
- Canadian French: **Copier les paroles** / **Oui** / **Non**. Note:
  « Quand Plex a des paroles synchronisées, Crate écrit un fichier .lrc à côté
  de chaque chanson. Beaucoup de baladeurs affichent ces paroles. »
- Guide section in both languages, and a line in `README.md` and
  `README.fr.md`.

## Story 3: lyrics leave with the song

As the owner of the player
I can remove a song or an album that Crate copied
so that the lyrics file Crate wrote is gone too, and nothing else is.

### Acceptance criteria

1. Removing a song Crate copied also removes the lyrics file Crate wrote for
   it, when no remaining song in that folder still needs that name.
2. Removing the album removes those lyrics files with it.
3. A lyrics file that Crate did not write stays, unless a person deletes the
   matching song that Crate did not copy, as today.
4. Replacing a song under a new name (for example after a format change) writes
   the new lyrics file and removes the old one that Crate wrote.
5. By itself, Crate still deletes only files it wrote. Paths stay inside the
   music folder.

### English and French copy

- The guide already says that a lyrics file goes with a song Crate did not
  copy. It gains the same fact for songs Crate copied.

## Story 4: the real server and the real player

As Léon
I can try this with my own Plex library and my own player
so that we know the player shows the lyrics, and Plex really hands them over.

### Acceptance criteria

1. The simulated server lists lyric streams and serves their text, in the
   shapes the real server uses.
2. `docs/release-readiness.md` gains the matching lines: copy a song that has
   lyrics, see the `.lrc` file, see whether the player shows it, remove the
   song, see the lyrics file gone.
3. Those lines are run with the real server and the real player before a
   release that includes this intent.

### English and French copy

- The new guide section, in both languages.

## Mapping check

- Every acceptance criterion belongs to a story.
- Stories 1 to 3 are the product. Story 4 is the check with the real ones.

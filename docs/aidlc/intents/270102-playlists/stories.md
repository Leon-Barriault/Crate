# Stories

Intent: 270102-playlists

## Story 1: find a playlist

As someone who made playlists in Plex
I can see them next to my albums
so that I pick a list I already know.

### Acceptance criteria

1. A tab **Playlists** lists the audio playlists of the chosen library, with
   their pictures, titles and song counts.
2. A smart playlist is in that list, marked as smart.
3. Typing finds a playlist by title. Accents do not matter.
4. A playlist page shows its songs in playlist order, with artist, album and
   length.
5. When the library has no playlist, the tab says so.
6. The page works with the keyboard alone, and in a window 360 pixels wide.
7. Video playlists, photo playlists, and playlists of another library are not
   shown.

### English and French copy

- "Playlists" / « Listes de lecture »
- "Search albums, artists, songs, playlists" /
  « Chercher un album, un artiste, une chanson, une liste de lecture »
- "There are no playlists in this library yet." /
  « Il n’y a pas encore de liste de lecture dans cette bibliothèque. »
- "Smart" / « Intelligente »
- Song counts, empty results.

## Story 2: put it on the player

As someone about to leave the house
I can press one button
so that the playlist plays on my MP3 player, in its own order.

### Acceptance criteria

1. Songs are in `Music/Playlists/<playlist>/`, named `01 Artist - Title.mp3`,
   in playlist order. The folder name of the playlist is cleaned for the player.
2. After the last song, `Playlist.m3u8` in that folder lists those files, in
   the same order, with relative names.
3. Each song lasts as long as Plex says, within 2 seconds. Title, artist, album
   and cover can be read from each file, with accents.
4. A song already in that playlist folder, in the current format, is not copied
   twice. A song that sits in an album folder is copied into the playlist
   folder, unless Léon decides otherwise at Gate 1.
5. The same song twice in the playlist becomes two files, unless Léon decides
   otherwise at Gate 1.
6. When the playlist does not fit, nothing more is copied and the page says how
   much room is missing.
7. When the player is unplugged, the page says so. Copying goes on when the
   same player is back, and no half-written song stays behind. The `.m3u8` is
   there only when the songs asked for are all there.
8. "Cancel" stops within 2 seconds and leaves only complete songs.
9. When one song fails, the others are copied, and the page names the song that
   is missing and offers to try again.
10. A smart playlist copies the songs that are in it at the moment Copy is
    pressed.
11. The original files stay the default. MP3 is the same setting as for albums.

### English and French copy

- "Copy to player" / « Copier sur le baladeur », as today.
- "Copying {title}" / « Copie de {title} »
- Every error with what to do next.
- Guide: how to copy a playlist, in both languages.

## Story 3: know what is on it

As the owner of the player
I can see the playlists on it and take one off
so that there is room for the next list.

### Acceptance criteria

1. The page of the player shows playlists apart from albums, with their songs
   and their size.
2. Playlists on the player are marked in the library.
3. "Remove" asks once, and deletes only files that Crate wrote in that playlist
   folder, including the `.m3u8`. Album copies of the same songs stay.
4. A single song of a playlist can be removed. The `.m3u8` is written again
   without it.
5. Removing an album leaves the playlist folders as they are.
6. Songs that were copied or deleted in the Explorer are noticed when that page
   opens.
7. Copying a playlist that is already on the player brings the playlist folder
   in line with Plex, unless Léon decides otherwise at Gate 1.

### English and French copy

- "Remove from the player" / « Retirer du baladeur »
- "Playlists" / « Listes de lecture » on the page of the player.
- Guide: how to see and remove a playlist, in both languages.

## Story 4: the rest of Crate stays true

As someone who already uses Crate
I can still copy albums as today
so that playlists do not change the player I already filled.

### Acceptance criteria

1. Albums still land in `Music/<artist>/<album>/`, with the same names as today.
2. A record written by the current Crate still loads, and its albums stay.
3. An older Crate that finds a record with playlists still shows the albums, and
   treats playlist files as songs it did not copy, without deleting them by
   itself.
4. The README no longer says that Crate does not copy playlists. It still says
   that Crate does not play music, and does not keep the player in sync by
   itself.
5. English and French stay in parity.

### English and French copy

- README and both guides: what Crate does, and what it does not do.

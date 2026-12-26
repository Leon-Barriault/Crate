# Stories

Intent: 261226-albums-to-player

## Story 1: connect once

As the owner of the music
I can sign in with my Plex account one time
so that Crate finds my server and shows my albums every time I open it.

### Acceptance criteria

1. "Sign in with Plex" opens Plex in the browser. Crate shows the music within
   10 seconds after the sign-in is accepted there.
2. With one server and one music library, nothing has to be chosen. With more,
   Crate asks once and remembers.
3. After closing and opening Crate, the music is there without a new sign-in.
4. When the server does not answer, the page says which computer is missing and
   tries again by itself.
5. The token is encrypted on disk and appears in no log.
6. A page from another site, open in the same browser, cannot use Crate.

### English and French copy

- Every text of the app is in both catalogues, covered by the parity check.

## Story 2: find an album

As someone who wants music
I can browse by cover or type a few letters
so that I find an album in seconds.

### Acceptance criteria

1. Albums sort by date added, artist, title and year. Artists are listed too.
2. Typing filters albums and artists at once, and finds songs on the server.
   Accents do not matter.
3. An album page shows its songs with their length, and the format on the
   server.
4. A library of 5,000 albums scrolls without waiting for all of them.
5. The page works with the keyboard alone, and in a window 360 pixels wide.

### English and French copy

- Sort names, search hint, empty results.

## Story 3: put it on the player

As someone about to leave the house
I can press one button
so that the album plays on my MP3 player.

### Acceptance criteria

1. Songs are in `Music/<artist>/<album>/`, named `01 Title.mp3`, in an order the
   player keeps. Several discs become `1-01 Title.mp3`.
2. Each song lasts as long as Plex says, within 2 seconds.
3. Title, artist, album, album artist, track, year and cover can be read from
   each file, with accents.
4. An MP3 on the server is not converted again. Its sound is copied bit for bit.
5. Songs already on the player are not copied twice.
6. When the album does not fit, nothing is copied and the page says how much
   room is missing.
7. When the player is unplugged, the page says so. Copying goes on when the same
   player is back, and no half-written song stays behind.
8. "Cancel" stops within 2 seconds and leaves only complete songs.
9. When one song fails, the others are copied, and the page names the song that
   is missing and offers to try again.

### English and French copy

- "Copy to player" / « Copier sur le baladeur », "On the player" /
  « Sur le baladeur », and every error with what to do next.

## Story 4: know what is on it

As the owner of the player
I can see what is on it and take an album off
so that there is room for the next one.

### Acceptance criteria

1. The page shows the player within 5 seconds after it is plugged in, with its
   free room and the albums Crate put there.
2. Albums on the player are marked in the library.
3. "Remove" asks once, and deletes only files that Crate wrote.
4. What was already on the player is counted. By itself, Crate never touches it.
5. "Eject" makes the player safe to unplug, or says what to do.

Added at Gate 2, on Léon's request (2026-12-26, 10:22):

6. A page shows every album and every song on the player, with their size. What
   Crate did not copy is there too.
7. A single song can be removed, on that page and on the page of its album.
8. Songs that were copied or deleted in the Explorer are noticed when that page
   opens.

Added as Bolt B2, by Léon's decision (2026-12-26, 10:55):

9. A song that Crate did not copy can be deleted there, and so can all songs of a
   folder. Crate asks each time. The button says that it is for good, and how many
   songs it is about.
10. Only songs that Crate found in the music folder can go this way. Lyrics go
    along with their song. Everything else on the player stays.

### English and French copy

- "Remove from the player" / « Retirer du baladeur », "Eject" / « Éjecter ».

## Story 5: it feels like Plexamp

As someone who uses Plexamp
I can recognise the same calm, colourful pages
so that I need no explanation.

### Acceptance criteria

1. An album page takes its colours from its cover, and text on it keeps a
   contrast of at least 4.5 to 1.
2. The player's display shows the album being copied, and how far it is.
3. With reduced motion, nothing flies or fades.
4. The first language is the one of the computer. EN / FR changes it at once and
   is remembered.
5. The name, the icon and every drawing are Crate's own.

### English and French copy

- The language switch.

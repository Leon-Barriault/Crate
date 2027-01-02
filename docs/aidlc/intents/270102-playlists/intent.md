# Intent: playlists from Plex on the MP3 player

- Date: 2027-01-02
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Crate copies albums and single songs. The README says that it does not copy
playlists. A playlist is how many people already chose what they want to hear
on the way out: songs from several albums, in an order that is not the album
order.

Today that playlist stays in Plex. Putting it on the player means copying each
album, or each song, and then hoping the player will play them in the wanted
order. Simple players list a folder by file name, or by the order in which the
files were written. They do not know Plex.

The proposed screens are [at the end of this page](#screens).

## Users

Léon, at his Windows laptop, with the MP3 player plugged in. Anyone in the house
who already made playlists in Plex and wants those lists on the player.

## Outcome

Pick a playlist. It is on the player, in the playlist's order, with its names
and covers, and it plays from the first song to the last.

## In scope

- Show the audio playlists of the chosen music library, with their pictures.
- Open a playlist and see its songs in playlist order, with artist and album.
- Search playlists by title, together with albums, artists and songs.
- Copy a playlist, or one song of it, with the same button, drag, queue, format
  setting, cancel, retry and unplug behaviour as an album.
- Put the playlist on the player so that a simple player can play it in order.
- Show playlists on the page of the player, and remove a playlist or one of its
  songs.
- English and Canadian French.

## Out of scope

- Playing music.
- Creating, editing, or deleting a playlist in Plex.
- Video and photo playlists.
- Keeping the player in sync by itself when a playlist changes in Plex.
- Lyrics, beyond the lyrics files that already leave with a song Crate did not
  copy.
- A signed installer.
- Phones and players that do not appear as a drive in Windows (MTP).

## Constraints

- The constraints of the first version stay in force.
- Crate answers only to the computer it runs on.
- The Plex token stays in a header, never in an address, and never in a log.
- Text from Plex is shown as text, never as page code.
- Every path on the player is built from cleaned names and stays inside the
  music folder.
- By itself, Crate deletes only files that are in its own record.
- English and French change together.
- An older Crate that finds a newer record still reads the albums. A newer Crate
  still reads a record that has no playlists.

## Proposed behaviour, for Gate 1

These are proposals. Léon decides.

### How playlists appear

- A third tab, **Playlists**, next to Albums and Artists.
- Each playlist is a cover, its title, and how many songs it holds. The cover is
  the picture Plex already made for the playlist.
- A smart playlist is shown like any other, with the word Smart under the title.
- The page of a playlist looks like the page of an album: picture, title, one
  round button, then the songs in playlist order. Each line names the song, the
  artist and the album.
- A check mark means that this playlist is on the player.
- Search finds a playlist by title. Accents do not matter.
- Playlists of another library, and playlists that are not music, stay hidden.
- Folders of playlists in Plex are not shown as folders. Their playlists appear
  in the same list.

### How they land on the player

Simple players do not agree on playlists. Many never open an `.m3u` file. Those
that do often want Windows line ends, backslashes, or a file in the root of the
drive. Some want UTF-8, some want the old Windows encoding. Crate cannot know
which player is plugged in.

What every player Crate already supports can do is open a folder and play the
files in the order of their names, which is also the order in which Crate writes
them.

Proposed:

1. A playlist lands in `Music/Playlists/<playlist title>/`.
2. Songs are named `01 Artist - Title.flac`, numbered in playlist order, and
   written one at a time under that final name.
3. After the last song, Crate writes `Playlist.m3u8` in that folder: UTF-8,
   Windows line ends, relative names, no drive letter. A player that reads it
   can show the playlist by name. A player that ignores it still plays the
   folder in order.
4. The folder name `Playlists` stays in English on the player, so that changing
   the language of Crate does not rename folders.

The same song that is already on the player as part of an album is copied again
into the playlist folder. The album copy stays where it is. The playlist is then
a folder that plays by itself, even on a player that has never heard of `.m3u`.
The page says how much room the playlist needs, including those second copies.

A song that appears twice in the playlist is copied twice, with two numbers.

A smart playlist is copied as it is at the moment Copy is pressed. Later changes
in Plex do not move files by themselves.

### Duplicates, resume, removal

- Pressing Copy twice does not make two copies of the same playlist.
- Songs already in that playlist folder, in the current format, are not copied
  again.
- When the playlist does not fit, nothing more is copied and the page says how
  much room is missing.
- When the player is unplugged, the page says so. Copying goes on when the same
  player is back. A half-written song is removed. The `.m3u8` is written only
  when every song asked for is there, so a half playlist never looks finished.
- Cancel stops within 2 seconds and leaves only complete songs.
- When one song fails, the others are copied, and the page names the song that
  is missing.
- Copying the playlist again, after it changed in Plex, adds missing songs and
  takes out of the playlist folder the songs that are no longer in the list.
  Album copies stay.
- Remove, on the playlist, asks once and deletes only files Crate wrote in that
  playlist folder, including the `.m3u8`. Songs of the same titles that sit in
  album folders stay.
- Removing an album does not remove that album's songs from a playlist folder.
- A song taken out of a playlist folder leaves its lyrics file when no remaining
  song of that name still needs it, as today.

### What was checked before writing this plan

- **Plex lists audio playlists** at `/playlists?playlistType=audio`. Each item
  has a title, a picture, a song count, and whether it is smart. Sources:
  [Plex's API reference](https://developer.plex.tv/pms/),
  [Plexopedia](https://www.plexopedia.com/plex-media-server/api/playlists/view-items/).
- **The songs of a playlist** are at `/playlists/<id>/items`. Without a page
  size, Plex sends 20, as it does for album songs. Crate already asks for more.
- **A song in a playlist** carries the same keys as a song of an album: its own
  key, its album, its artist, and its files.
- **The picture of a playlist** is under `/playlists/`, not under `/library/`.
  Crate today fetches pictures only under `/library/`. That check has to grow,
  and still refuse any other path.
- **Cheap players and `.m3u`:** FiiO documents `.m3u` and `.m3u8`, relative
  paths, and UTF-8. A typical very cheap player such as the AGPTEK A20 plays
  `.m3u` only with Windows line ends and backslashes. Many players in the same
  class have no playlist menu at all. A numbered folder is the only method that
  works on all of them.
- **Not checked yet:** Léon's own playlists on the real server, and whether his
  player opens an `.m3u8`. The numbered folder does not depend on that.

## Open questions

Léon answers these at Gate 1. Each one has a proposed answer.

1. **What lands on the player.** Proposed: a folder `Playlists/<title>/` with
   numbered files in playlist order, plus `Playlist.m3u8` in that folder.
   Alternative: copy songs into their album folders and write only an `.m3u8`.
   That uses less room, and fails on a player that ignores playlists.
2. **Songs already copied as part of an album.** Proposed: copy them again into
   the playlist folder. The album stays complete. Alternative: do not copy them
   again, and rely on the `.m3u8` to point at the album files.
3. **Smart playlists.** Proposed: show them, and copy the songs that are in the
   list at that moment. Alternative: ordinary playlists only.
4. **The same song twice in one playlist.** Proposed: keep both, with two
   numbers. Alternative: keep the first only.
5. **Copying a playlist that is already on the player, after it changed in
   Plex.** Proposed: add what is missing, and remove from the playlist folder
   what is no longer in the list. Alternative: only add, and leave extra songs
   until someone removes the playlist.
6. **A song that is not in the chosen music library.** Proposed: skip it, copy
   the rest, and name the missing song. Alternative: refuse the whole playlist.
7. **The name of the folder on the player.** Proposed: always `Playlists`.
   Alternative: `Playlists` or `Listes de lecture`, following the language of
   Crate at the moment of the copy.

## Specialist notes

### Product and UX

- One colour still has one meaning. Marigold is the player, and whatever goes
  to it.
- A playlist card uses the same round copy button, the same check mark, and the
  same drag onto the player as an album.
- The display of the drawn player shows the playlist being copied, and how far
  it is.
- The page of the player lists playlists apart from albums, so that a playlist
  is not mistaken for an album of the same name.
- An empty list of playlists says so, and does not look like a missing library.
- The page works with the keyboard alone, and in a window 360 pixels wide.

### Security

- Playlist titles and song names from Plex are shown as text.
- A picture is fetched only from `/library/` or from `/playlists/<id>/composite/`.
  Any other path is refused, as today.
- The token stays in a header.
- Folder and file names are cleaned for FAT32. A path that would leave the music
  folder is refused.
- The `.m3u8` lists only files inside that playlist folder. It never names a
  path outside the music folder.
- By itself, Crate deletes a playlist file only when that path is in its record.

### Architecture and code quality

- Playlists are a new kind of thing in the domain, next to albums. The copy
  queue already knows how to fetch, convert, tag, write, pause and resume. It
  gains a job for a playlist, with playlist order instead of album order.
- The record on the player gains playlists, with a new version number. An older
  record without playlists still loads. Album keys stay `server/album`. Playlist
  keys are `server/playlist/<id>`, so that a playlist and an album with the same
  Plex number cannot collide.
- `MusicServer` gains the list of playlists and the songs of one playlist. The
  simulated server learns the same endpoints, including the 20-item page.
- Pictures of playlists stay behind the same local `/api/picture` door.
- The `shelf` topic stays small. The page of the player still asks for details
  at `/api/contents`.
- English and French catalogues, the README, and both guides change together.
- Tests: domain rules for names, numbers and the `.m3u8`; the copy queue with
  fakes; the simulated Plex server; the whole app; the pages in a real browser,
  in both languages.

## Screens

These are drawings: no product code exists for them yet. The albums are
invented.

| The playlists and the player | A playlist |
|---|---|
| ![The Playlists tab, with composite covers on the left and the orange player copying Road trip](screens/playlists.jpg) | ![A playlist page with songs from several albums, in playlist order, and one round button to copy it](screens/playlist.jpg) |

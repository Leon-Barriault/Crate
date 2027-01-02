# Intent: lyrics next to the songs on the player

- Date: 2027-01-02
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Crate copies songs to the MP3 player. Many cheap players can show lyrics when a
`.lrc` file sits next to the song and has the same name. Today those files stay
on the server. When Crate rewrites names and covers, lyrics that lived inside
the original MP3 or FLAC file are left behind as well.

Crate already knows about lyrics on the way out: a `.lrc` file with the same
name goes when a person deletes a song that Crate did not copy. Songs that Crate
itself copied leave their lyrics behind, because Crate never wrote any.

## Users

Léon, at his Windows laptop, with the MP3 player plugged in. Anyone who wants
the words of a song on that player.

## Outcome

When a song is copied, and Plex has timed lyrics for it, the player also has a
`.lrc` file with the same name as the song. A setting turns that off. Turning
the setting on later adds missing lyrics files for songs already on the player.
Removing the song takes the lyrics file with it.

## In scope

- Ask the user's own Plex server for the lyrics it already has for a song:
  local sidecar files and LyricFind lyrics that Plex already attached.
- Write a sidecar `.lrc` file next to each copied song, named like the song,
  when those lyrics are timed.
- A setting to copy lyrics, or not. On by default.
- When the setting is turned on later, add missing `.lrc` files for songs
  already on the player, without copying those songs again.
- Count the lyrics files in the room check, and write them down so Crate can
  remove them later.
- When a song Crate copied is removed, or replaced under another name, its
  lyrics file goes with it, unless another song in that folder still needs that
  name.
- English and Canadian French for the setting, the guide, and the README.
- Tests against a simulated Plex server that repeats what the real one does
  with lyrics.

## Out of scope

- Showing lyrics in Crate. Crate does not play music.
- Fetching lyrics from LyricFind, Musixmatch, or any other service. Crate talks
  to Plex and to the user's server, and to nobody else.
- Copying `.txt` lyrics as `.txt`. Cheap players look for `.lrc`.
- Writing a `.lrc` file when Plex only has plain, unsynced lyrics.
- Embedding lyrics in the song (USLT, Vorbis `LYRICS`, and the like).
- Playlists, and a signed installer. Those are other intents.
- Changing lyrics on the server.

## Constraints

- Crate answers only to the computer it runs on
- No password, token or private address in Git or in a log
- Nothing that Crate did not write is deleted without a person's yes
- English and French parity for user-facing text
- Existing quality gates stay in force
- The token stays in a header. A lyrics address from Plex is used only when it
  is a stream of this server (`/library/streams/…`).
- Lyrics from Plex are data. They are written to a file. They are never page
  code, and they never go into a log.
- Crate never leaves the music folder.

## What Plex exposes

This was learned from Plex's own support pages, from Plex's API notes, and from
other open-source clients. Léon's real server was not asked in this run. The
release check has to confirm the same facts there. When the real server behaves
differently, the simulated server changes first.

### Sidecar `.lrc` and `.txt` on the server

Plex reads a lyrics file that sits next to a song and has the same name, with
`.lrc` (timed) or `.txt` (plain). After a metadata refresh, those files become
lyric streams on the track. This does not need Plex Pass.

This is the source Crate can count on, when the files are there and Plex has
indexed them.

### LyricFind, through Plex

With Plex Pass, Plex can attach LyricFind lyrics to a track. They show up as
the same kind of lyric stream. Some are timed, some are plain. Coverage depends
on the country, the match, and the subscription. Plex says an internet
connection is needed to view them in Plex apps. Whether the user's server still
hands the text to a client on the home network, without that client going to
LyricFind, is a fact for the release check.

Crate would only ask the user's server. It would not call LyricFind itself.

### Embedded lyrics (USLT, Vorbis `LYRICS`, and the like)

Plex's support page says lyrics inside the track metadata are not supported.
The API is built around sidecar files and LyricFind. Embedded lyrics are not a
reliable Plex source.

Crate already downloads the original file. It could read USLT from an MP3, or
`LYRICS` from a FLAC, on this computer. Today it throws those tags away when it
writes names and covers. A converted MP3 from Plex arrives with no ID3 tag at
all, so embedded lyrics in the original would have to be read before conversion.

### How a client asks

A track's metadata can list streams with `streamType` 4. Each lyric stream has a
format (`lrc` or `txt`), often a `timed` flag, a provider
(`com.plexapp.agents.localmedia` or `com.plexapp.agents.lyricfind`), and a key
such as `/library/streams/123`. Fetching that key returns the lyrics.

The list of songs of an album (`/children`) does not say the sample rate. Crate
already asks for one song's full metadata for that. Lyric streams are expected
to work the same way: the album list is not enough, each copied song needs its
own metadata. That too is for the real server to confirm.

The body of a lyric stream is not always the same. Clients have seen raw LRC,
plain text, and a JSON document of lines and offsets. Crate has to accept the
shapes the real server actually sends, and the simulation has to copy those
shapes.

The token stays in `X-Plex-Token`. Crate already asks for JSON.

### What is reliably available

| Source | Reliable for Crate? |
|---|---|
| Local `.lrc` / `.txt` that Plex has indexed | Yes, when the files are there and metadata was refreshed. Confirm on Léon's server. |
| LyricFind lyrics that Plex already attached | Only with Plex Pass, a match, and a licensed country. Same API as local lyrics. Confirm on Léon's server. |
| Embedded USLT / `LYRICS` through the Plex API | No. Plex says it does not use them. |
| Embedded lyrics read from the file Crate downloaded | Possible on this computer, without another service. Lost today when tags are rewritten. |
| A third-party lyrics site | Out of scope, unless Léon asks for it. |

## Decisions, answered by Léon at Gate 1

1. **Default of the setting.** Copy lyrics is on. A setting turns it off.
2. **Which lyrics from Plex.** Local sidecar lyrics and LyricFind lyrics that
   Plex already has on the server. Crate still talks only to that server.
3. **On the player.** A sidecar `.lrc` file only. No USLT embedding.
4. **Plain lyrics.** When Plex only has unsynced text, Crate writes no `.lrc`
   file.
5. **Songs already on the player.** When lyrics are turned on later, Crate adds
   missing `.lrc` files without copying those songs again.
6. **The player.** Léon's player shows a `.lrc` next to a song.
7. **The library.** Léon's Plex library already shows lyrics.
8. **Plex Pass.** Léon has it.

## Behaviour after Gate 1

1. A setting **Copy lyrics** is on by default.
2. Crate asks Plex for lyric streams of each song. It prefers a timed stream.
   Local and LyricFind streams are both used.
3. The file on the player is `.lrc`, UTF-8, next to the song, with the same
   name. Only timed lyrics are written.
4. Missing lyrics never fail the song. The song is copied, and no lyrics file
   is written.
5. A lyrics file Crate wrote is Crate's. It is recorded, counted in the room
   check, and removed with the last song that needs its name. A lyrics file
   that was already on the player is left alone, unless a person deletes the
   matching song that Crate did not copy, as today.
6. Songs already on the player are not copied twice. If lyrics are on and the
   `.lrc` is missing, Crate adds it without copying the song again.
7. Turning the setting off leaves lyrics already on the player. Removing the
   song still removes the lyrics file Crate wrote.

## Specialist notes

### Product and UX

- One new setting, next to the format. No extra button on each album.
- The page does not show the lyrics. The player does, if it can.
- A song without lyrics looks the same as today.
- The guide says where the `.lrc` files go, and that the player has to know how
  to read them.

### Security

- Lyrics are fetched from the identified server only, with the token in a
  header.
- A stream key is used only when it starts with `/library/streams/` and stays
  on that server.
- The text is written as a file. It is not logged, and it is not put into the
  page.
- Paths of lyrics files are built from the song's path, then checked to stay
  inside the music folder.
- By itself, Crate deletes a lyrics file only when it wrote that file, or when
  a person deleted the matching song that Crate did not copy, as decision 0005
  already allows.

### Architecture and code quality

- Domain: the name of a lyrics file from the name of a song; which songs still
  need a lyrics file. `lyrics_without_a_song` already does the second for
  `.lrc`.
- Ports: the music server can hand over lyrics for a song. The player files can
  write a small text file. The record can remember a lyrics path.
- Application: the copy queue writes lyrics after the song is complete. Removal
  of Crate's own songs also removes lyrics Crate wrote.
- Infrastructure: Plex reads streams and fetches `/library/streams/…`. The
  simulated server grows the same behaviour. The record on the player gains the
  lyrics paths, without trusting a damaged record.
- The page and the catalogues gain the setting. `make arch` stays in force.
  Standard library only.

## What already exists

- Removing a song Crate did not copy already takes a `.lrc` file of the same
  name, when no remaining song needs it. See
  [0005](../../../decisions/0005-songs-that-crate-did-not-copy.md).
- Removing a song Crate copied does not take a lyrics file today.
- MP3 and FLAC tags are written new. Embedded lyrics in the original do not
  survive that rewrite.
- Other formats are copied untouched, so their embedded lyrics would still be
  in the file. Those formats have no sidecar unless this intent adds one.

# Crate writes the names and covers, and lets Plex convert

Status: accepted.
Date: 2026-12-26.
Owner decision inside: the original files are the default.

## Context

An MP3 player sorts by the names inside each file. Plex removes those names from
an MP3 file when it sends it. A FLAC file keeps them, but it can also carry a
cover of several megabytes, which slows down simple players or silences them.

Léon's albums are FLAC. Not every player reads FLAC.

## Decision

1. The original files are the default on the player (Léon, Gate 1). MP3 at 320 or
   192 kbps is a setting.
2. Crate writes names and a small cover into every MP3 and FLAC file, from the
   Plex library. The sound itself is copied bit for bit. Other formats are copied
   untouched.
3. MP3 files use ID3v2.3, with UTF-16 for anything beyond plain ASCII. This is
   what the simplest players read correctly.
4. Covers are JPEG pictures of 500 pixels inside the song. There is no loose
   picture file, because a player would list it as a photo.
5. When MP3 is wanted, an MP3 file is never converted again. Other files are
   converted by the server, or by ffmpeg when it is installed on the laptop.
6. A conversion has no announced length, so Crate counts the seconds in the
   result. A song that is too short is refused, not copied.

## Consequences

- A file on the player is not byte for byte the file on the server. Its sound is.
- Whether a certain player reads FLAC is a question for the release check.

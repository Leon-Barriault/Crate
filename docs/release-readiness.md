# Release readiness

The automated gates use a simulated Plex server and a simulated player. They
cannot hear music. Before a version is tagged, run this list on the laptop, with
the real server and the real player, and write the result in the release section
of the intent's `gates.md`.

| # | Check | Expected |
|---|---|---|
| 1 | Sign in with Plex | The albums appear, with their covers |
| 2 | Close Crate and open it again | The albums appear without a new sign-in |
| 3 | Copy one album | The album is marked as on the player |
| 4 | Unplug the player, and play the album on it | The songs are in order, each one plays to its end |
| 5 | Look at the player's own library | Artist, album, titles with accents, and the cover are right |
| 6 | Unplug the player in the middle of a copy, and plug it back in | Crate says so, and goes on |
| 7 | Click the drawn player. Remove the album, then delete one song that Crate did not copy | Both are gone. Everything else is still there |
| 8 | Eject | Windows says that the player can be unplugged, or the drive disappears |
| 9 | Switch to French, and do 3 again | No English is left on the page |

If the player does not play FLAC, change the format in the settings to MP3 and
do 3 to 5 again. Write down which formats this player reads.

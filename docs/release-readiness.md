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
| 14 | Copy a song that Plex shows timed lyrics for | A `.lrc` file with the same name is next to the song, and the player shows the lyrics |
| 15 | Turn **Copy lyrics** off, copy another song, then turn it on | The second song has no lyrics file until the setting is on again. Then the file appears without copying the song again |
| 16 | Remove the song from check 14 | The song and its `.lrc` file are both gone |

If the player does not play FLAC, change the format in the settings to MP3 and
do 3 to 5 again. Write down which formats this player reads.

## The installers

GitHub tries both out on a clean Windows. These need a person and another computer:

| # | Check | Expected |
|---|---|---|
| 10 | `PYTHON` in `packaging/windows/build.py` is the newest 3.14, and the workflow "Installers" names the same one | No known security problem goes out with Crate |
| 11 | Download the 64-bit installer on a computer that has never seen Crate, and open it | What Windows says is what the README says. Crate opens |
| 12 | Do 1 and 3 there | The albums appear, and one arrives on the player |
| 13 | Open the 32-bit installer on a 32-bit Windows 10, when there is one | Crate opens. Without such a computer, write down that this was not checked |
| 17 | If this version was signed, open the installer's properties, then install it and open the uninstaller's properties | Both signatures are valid. The publisher is SignPath Foundation. `pythonw.exe` is still signed by the Python Software Foundation |
| 18 | On a computer with Smart App Control, open the signed 64-bit installer | Crate installs and opens. If there is no such computer, write down that this was not checked |

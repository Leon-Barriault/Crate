# Using Crate

<!-- section: start -->
## The first time

1. Plug in your MP3 player.
2. Open **Crate** from the Start menu.
3. Press **Sign in with Plex**. Your browser opens. Sign in there.
4. Go back to the Crate window. Your albums are there.

You do this only once. If you have more than one music library, Crate asks which
one to show.

<!-- section: copy -->
## Copy an album

Point at a cover and press the round button. You can also drag the cover onto the
player, or open the album and press **Copy to player**.

To copy one song, open the album, point at the song, and press the small button
at the end of the line.

The display of the drawn player shows the album that is being copied. You can add
more albums while it works. They wait in line.

<!-- section: playlists -->
## Copy a playlist

Open the **Playlists** tab. Point at a playlist and press the round button, or
open it and press **Copy to player**. The songs land in a folder named after the
playlist, in playlist order. A song that is already on the player as part of an
album is copied again into that folder, so the playlist plays by itself.

A smart playlist is copied as it is at that moment. If the playlist changes in
Plex, copy it again: missing songs are added, and songs that left the list leave
the playlist folder. The album copies stay.

<!-- section: see -->
## See what is on the player

The right side shows the room that is left and the albums that Crate copied. In
the library, a small check mark means that an album is on the player.

Click the drawn player to see everything on it: every album, its songs, and how
much room they take. Sort by size to find what takes the most room. Songs that
Crate did not copy are at the bottom.

<!-- section: remove -->
## Remove an album or a song

Click the drawn player. Press the bin next to an album. To remove one song, click
the album first, and press the bin next to the song. Crate asks once.

You can also do this on the page of an album in the library: point at a song that
is on the player, and its check mark becomes a bin.

Songs that Crate copied stay on your server, so you can copy them again.

Songs that Crate did not copy have a bin too, one by one or for a whole folder.
Crate cannot bring those back, and a player has no recycle bin. That is why the
button says **Delete for good**. A lyrics file with the same name goes along with
its song. The same is true of a song Crate copied: its `.lrc` file goes too.

<!-- section: format -->
## Choose the format

Crate copies the original files. If your player does not play them, open the
settings and choose **MP3, 320 kbps**. Then copy the album again. The new songs
replace the old ones.

<!-- section: lyrics -->
## Copy lyrics

Crate copies lyrics when Plex has timed lyrics for a song. It writes a `.lrc`
file next to the song, with the same name. Many players show those lyrics.

If you do not want those files, open the settings and turn **Copy lyrics** off.
Songs already on the player keep the lyrics files they have. Turn the setting
on again, and Crate adds the missing files without copying the songs again.

When you remove a song, its lyrics file goes with it.

<!-- section: unplug -->
## Unplug the player

Wait until the display shows the room that is left. Then press **Eject**, and
unplug the player.

If the player is unplugged too early, plug it back in. Crate goes on where it
stopped.

<!-- section: update -->
## Update or remove Crate

Open a newer installer to update. Your sign-in and your settings stay. When Crate is
copying, the installer waits until it is done.

To remove Crate, open the settings of Windows, choose **Apps**, **Installed apps**,
and remove **Crate** there. It asks whether this computer should also forget your Plex
sign-in. The music on your player stays.

<!-- section: trouble -->
## When something goes wrong

**The player does not appear.** Windows has to show it as a drive in the File
Explorer. Some players ask on their own screen what they should do. Choose "USB
storage" or "MSC", not "MTP".

**The server does not answer.** The computer with Plex must be on, and Plex must
run. Crate tries again by itself.

**The player does not play the songs.** Choose MP3 in the settings, and copy the
album again.

**A song was not copied.** The line on the right says which song, and why. Press
the round arrow to try again.

**Windows says that it protected your PC.** Crate is not signed yet, so Windows does
not know who made it. Choose **More info**, then **Run anyway**. Download Crate only
from its own page on GitHub.

**Windows blocks it, and there is no Run anyway.** Smart App Control is turned on. It
lets no unsigned program through, and Crate is not signed yet. Leave that protection
as it is, and use Crate on another computer.

**Something else.** Crate writes what happened in this file:
`%LOCALAPPDATA%\Crate\crate.log`. It holds no password and no key.

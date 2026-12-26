# Units of work

Intent: 261226-albums-to-player

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Rules | 3, 4 | none | File names for FAT32, song order, sizes, and the record of what is on the player. No disk, no network. |
| U2 Plex | 1, 2 | U1 | Sign-in, finding the server, library, search, covers, downloads, conversion. |
| U3 Player | 3, 4 | U1 | Finding the drive, room left, writing, removing, ejecting. |
| U4 Sound files | 3 | U1 | Tags and covers for MP3 and FLAC. Checking that an MP3 is complete. |
| U5 Copying | 3 | U1, U2, U3, U4 | The queue: order, progress, cancel, unplugged player, failed songs. |
| U6 Window | 1 to 5 | U2, U5 | Local server, pages, English and French. |
| U7 Start and guides | 1, 5 | U6 | Launcher, shortcut, icon, README and guide in both languages. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
- U2, U3 and U4 can be built in parallel after U1.

# Units of work

Intent: 270102-playlists

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Rules | 2, 3, 4 | none | Playlist order, folder and file names, the `.m3u8` text, playlist keys, and the record of playlists on the player. No disk, no network. |
| U2 Plex | 1, 2 | U1 | List audio playlists, read one playlist and its songs, fetch its picture. Page size, smart playlists, the simulated server. |
| U3 Player | 2, 3, 4 | U1 | Write and remove playlist folders, the `.m3u8`, and the new record. Old records still load. |
| U4 Copying | 2, 3 | U1, U2, U3 | The queue for a playlist: order, room, duplicates, cancel, unplugged player, failed songs, copy again after a change in Plex. |
| U5 Window | 1 to 4 | U2, U4 | Tab, playlist page, search, marks, the page of the player, English and French. |
| U6 Guides | 2, 3, 4 | U5 | README, both guides, release-readiness lines for a playlist on the real player. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
- U2 and U3 can be built in parallel after U1.

# Units of work

Intent: 270102-lyrics

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Rules | 1, 3 | none | Name of a lyrics file from the name of a song. Which lyrics files leave with which songs. No disk, no network. |
| U2 Plex | 1, 4 | U1 | Read lyric streams on a track. Fetch `/library/streams/…`. Accept the bodies the real server sends. Simulated server repeats that. |
| U3 Player | 1, 3 | U1 | Write a small text file in the music folder. Record lyrics paths. Remove them with the song. Room left. |
| U4 Copying | 1, 2 | U1, U2, U3 | After a complete song, write lyrics when the setting is on. Missing lyrics never fail the song. |
| U5 Setting and words | 2, 3, 4 | U4 | Settings page, English and Canadian French, guide, README, release-readiness lines. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
- U2 and U3 can be built in parallel after U1.

# Units of work

Intent: 261226-windows-installers

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Folder | 1 | none | Crate and its Python in one folder that starts by itself. Finding the browser from a 32-bit program. |
| U2 Make room | 2, 3 | none | A way to ask a Crate that is open to end. It refuses while it is copying. |
| U3 Installer | 1, 2, 3 | U1, U2 | The script for Inno Setup: both languages, shortcut, update, removal. |
| U4 Checks | 1, 2, 3 | U3 | On GitHub: all tests in 32-bit too, then install, open, update and remove on a clean Windows. |
| U5 Versions | 4 | U4 | The workflow for a tag, checksums, notes, README and guides. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.

# Units of work

Intent: 270102-signed-windows-installers

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Sign | 1, 4 | none | Inno Setup `SignTool`, timestamp, and a build that stays unsigned when it is not asked to sign. |
| U2 Release | 1, 4 | U1 | The tag workflow signs, verifies, checks the signed installers, writes checksums of those files, and publishes them. Pull requests stay unsigned. |
| U3 Words | 2, 3 | U2 | README, guide, release notes, English and Canadian French. The new sentences go out with the first signed version. |
| U4 Record | 2, 5 | U2 | Decision record, `AGENTS.md`, `DEVELOPMENT.md`, and the release readiness lines, including Smart App Control. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
- Dependencies form a simple order. Units with no shared dependency may run
  in parallel.

# Bolt plan

Intent: 261226-windows-installers
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 to U5 | 1.5 | `feat/windows-installers` | All tests with 32-bit and 64-bit Python; both installers on a clean Windows: install, open, update, remove |

Sizes are building time. They do not include CI, or Léon's checks.

## Bolt B1

### Goal

Two files that anyone can open to get Crate.

### Acceptance criteria covered

1. Stories 1 to 4, all criteria

### Verification commands

```bash
make verify
make check-app
```

The new job "Installers" on GitHub does the rest, because it needs a Windows that
has never seen Crate.

### Demo for Léon

Download the 64-bit installer from the pull request, open it on another computer,
and copy an album.

### After the merge

The first version is Léon's release decision, with the check in
[docs/release-readiness.md](../../../release-readiness.md). Nothing is published
before that.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.

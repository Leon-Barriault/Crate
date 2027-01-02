# Bolt plan

Intent: 270102-signed-windows-installers
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1, U2 | 4 | `feat/signed-installers` | `make verify`; pull-request installers still unsigned and still pass; a tag path that signs only when the signing identity is present |
| B2 | U3, U4 | 2 | `docs/signed-installers` | `make verify`; `make i18n`; English and French say the same thing |

Sizes are building time. They do not include CI, Léon's identity check, or
the wait for Microsoft to validate that identity.

Construction does not start until Gate 1 is recorded, and until Léon has a
Public Trust certificate profile that can sign. The account setup is his,
and it is listed in [intent.md](intent.md).

## Bolt B1

### Goal

A tag can publish two signed installers. A pull request still publishes none,
and still tests unsigned ones.

### Acceptance criteria covered

1. Story 1, criteria 1 to 5
2. Story 4, criteria 1 to 4

### Verification commands

```bash
make verify
```

The jobs "Installers" and "Release" on GitHub do the rest. The pull-request
jobs must stay green without Azure. The signed path is proved on a tag, or
on a release rehearsal that Léon allows, after the certificate profile
exists.

### Demo for Léon

On the release rehearsal, download both installers, open Properties, and see
Digital Signatures. Then install the 64-bit one.

## Bolt B2

### Goal

The README, the guide, and the decision record match a signed Crate.

### Acceptance criteria covered

1. Story 2, criteria 2 and 3
2. Story 3, criteria 1 to 4
3. Story 5, criteria 1 and 2

### Verification commands

```bash
make verify
```

`make i18n` is part of `make verify`. The pages do not change.

### Demo for Léon

Read the install section of both READMEs, and the two Windows paragraphs of
both guides.

### After the merge

The first signed version is Léon's release decision. The new lines of
[docs/release-readiness.md](../../../release-readiness.md) are checked on a
computer that has never seen Crate, and on a computer with Smart App Control
when there is one.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification commands before coding starts.

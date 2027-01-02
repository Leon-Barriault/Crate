# Stories

Intent: 270102-signed-windows-installers

## Story 1: a signed installer

As someone who downloads Crate
I can open the installer
so that Windows can see who made it.

### Acceptance criteria

1. The 64-bit installer and the 32-bit installer of a tag each have a valid
   Authenticode signature, with a timestamp.
2. The temporary copies that Inno Setup runs, and the uninstaller, are signed
   with the same publisher.
3. `pythonw.exe` inside the installed folder is still signed by the Python
   Software Foundation.
4. When SignPath is configured, a signature that is missing, invalid, or
   without a timestamp stops the release. Until then, a tag may still publish
   unsigned installers, so the checks stay green.
5. The checksums on the release page are those of the signed files.

### English and French copy

- None in the installer itself. The publisher name comes from the certificate.

## Story 2: Smart App Control

As someone whose Windows has Smart App Control turned on
I can install Crate and open it
so that I am not blocked with no way to continue.

### Acceptance criteria

1. On a computer with Smart App Control turned on, the signed 64-bit installer
   starts, and Crate opens from the Start menu.
2. The README and the guide no longer say that Crate cannot be used where
   Smart App Control is on, once a signed version is the one people download.
3. The check is written in the release readiness list. If no such computer is
   at hand, the release notes say that this was not checked.

### English and French copy

- The README and the guide, in both languages: the paragraph about Smart App
  Control.

## Story 3: what SmartScreen may still say

As someone who downloads a newly signed Crate
I can read what Windows may show
so that a warning with the publisher's name is not a surprise.

### Acceptance criteria

1. The README and the guide say that Windows may still warn while the
   signature is new, and that the publisher's name is then shown.
2. They say to download Crate only from its own page on GitHub.
3. They no longer tell people to choose **Run anyway** as the normal path,
   once the published installers are signed.
4. English and Canadian French say the same thing.

### English and French copy

- `README.md` and `README.fr.md`.
- `docs/user/en/guide.md` and `docs/user/fr/guide.md`.
- The release notes of the first signed version.

## Story 4: only a tag is signed

As Léon
I can publish a version
so that the files people download are the signed ones, and a pull request
cannot sign.

### Acceptance criteria

1. The workflow for a tag signs both installers after they have passed the
   unsigned check, then checks the signed files, then publishes them.
2. A pull request still builds, installs, opens, updates and removes an
   unsigned installer. It needs no SignPath account.
3. The signing identity is not available to a pull request.
4. The release fails when the tag, the code and the changelog do not agree,
   as it does today.

### English and French copy

- None for the workflow. `DEVELOPMENT.md` and the decision record are in
  English, like the other developer documents.

## Story 5: the decision is written down

As someone who reads how Crate is released
I can see why the installers are signed, and what Léon decided
so that the old sentence "the first version is not signed" is no longer the
rule.

### Acceptance criteria

1. A decision record says which service signs, what is signed, and what
   SmartScreen may still do.
2. Decision 0006 points to that record. `AGENTS.md` no longer says that the
   first version is not signed, once the signed release path is on `main`.
3. Gate 1 is recorded before any of that Construction starts.

### English and French copy

- None. Decision records stay in English.

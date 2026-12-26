# Stories

Intent: 261226-windows-installers

## Story 1: install

As someone with a Plex server and an MP3 player
I can open one file
so that Crate is in my Start menu.

### Acceptance criteria

1. It needs no administrator, and works on a computer without Python.
2. It speaks English or French, like Windows.
3. Afterwards "Crate" is in the Start menu with its icon, and opens its first
   page.
4. The 64-bit installer says so when the computer is a 32-bit one.
5. All tests of Crate pass with the same version of Python, in 64-bit and in
   32-bit.

### English and French copy

- The installer, the README and the guide.

## Story 2: update

As someone who uses Crate
I can open a newer installer
so that I have the newer version, and nothing to set up again.

### Acceptance criteria

1. The Plex sign-in and the settings are still there.
2. A Crate that is open closes by itself. When it is copying, the installer says
   so and waits.
3. No file of the older version is left behind.

### English and French copy

- The sentence about copying.

## Story 3: remove

As someone who no longer wants Crate
I can remove it in the settings of Windows
so that nothing of it is left.

### Acceptance criteria

1. "Crate" is in the list of installed apps, with its version.
2. It asks whether to forget the Plex sign-in and the settings. Without an answer
   they stay.
3. Nothing is left in the program folder or in the Start menu.
4. The music on the player is not touched.

### English and French copy

- The question about the sign-in.

## Story 4: publish

As Léon
I can decide that a version is ready
so that everyone gets the same two files.

### Acceptance criteria

1. A tag `vX.Y.Z` on `main` builds both. A tag that does not match the version in
   the code stops the build.
2. Both are installed, opened, updated and removed on a clean Windows before
   anything is published.
3. The page of the version has both files, their checksums, and the notes from the
   changelog.
4. The README says which one to take, and what Windows says about an unknown
   publisher.

### English and French copy

- The README, in both languages.

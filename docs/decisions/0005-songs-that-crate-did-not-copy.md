# Songs that Crate did not copy

Status: accepted.
Date: 2026-12-26.
Owner decision: Léon.

## Context

The page of the player shows everything that is on it, also songs that came there
another way. Until now Crate only showed them. Léon wants to remove those too, to
make room from one place.

Deleting on a USB drive is permanent. Windows has no recycle bin for it, and
Crate cannot know whether the song exists anywhere else.

## Decision

1. A person can delete a song that Crate did not copy, or all songs of one folder.
2. Crate asks each time. The button says that it is for good, and how many songs
   it is about. The focus is on "Keep", and looking elsewhere is not a yes.
3. Only songs that Crate found by itself in the music folder are accepted. A path
   that comes from anywhere else is refused, and so is a song in Crate's own
   record.
4. A lyrics file goes along with the last song that has its name. Pictures and
   everything else stay. A folder goes when it is empty.
5. Nothing of this ever happens by itself.

## Consequences

- The rule "Crate deletes only what it wrote" now reads "by itself, Crate deletes
  only what it wrote".
- A song that is protected against writing stays, and the page says that the
  player refused.

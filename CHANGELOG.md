# Changelog

Released versions of Crate, in [Keep a Changelog](https://keepachangelog.com/)
form. Work merged to `main` that is not tagged yet is staged in
[UNRELEASED.md](UNRELEASED.md).

## [0.1.0] - 2026-12-26

The first version. Crate copies albums from your own Plex server to an MP3 player that
you plug into your computer.

### Added

- Sign in with Plex once. Crate finds your server and shows your albums. At home, this
  works without internet too.
- Browse by cover, sort, and search albums, artists and songs.
- Copy an album or a single song, with its names and its cover. The original files are
  the default. MP3 at 320 or 192 kbps is a setting.
- See everything that is on the player, and how much room it takes.
- Remove an album or a song. Crate can also delete songs that it did not copy. It asks
  each time, because those are gone for good.
- Pull out the player in the middle of a copy, and Crate goes on when it is back. Half a
  song never stays behind.
- Use it in English or in Canadian French.
- Installers for 64-bit and 32-bit Windows. They need no administrator. An update keeps
  your sign-in, and waits while Crate is copying.

### Known limits

- The 32-bit version passed every check on a 64-bit Windows. Nobody has tried it on a
  32-bit computer yet.

### En français

La première version. Crate copie les albums de votre propre serveur Plex sur un baladeur
MP3 branché à votre ordinateur.

- Connectez-vous à Plex une seule fois. Crate trouve votre serveur et montre vos albums.
  À la maison, cela fonctionne même sans Internet.
- Parcourez les pochettes, triez, et cherchez un album, un artiste ou une chanson.
- Copiez un album ou une seule chanson, avec les titres et la pochette. Les fichiers
  originaux sont copiés tels quels. Le MP3 à 320 ou 192 kbit/s est un réglage.
- Voyez tout ce qui est sur le baladeur, et la place que cela prend.
- Retirez un album ou une chanson. Crate peut aussi supprimer des chansons qu’il n’a pas
  copiées. Il demande chaque fois, parce qu’elles sont perdues pour de bon.
- Débranchez le baladeur pendant une copie : Crate continue quand il revient, et ne laisse
  jamais une moitié de chanson.
- Utilisez-le en français ou en anglais.
- La version 32 bits a réussi toutes les vérifications sur un Windows 64 bits. Personne ne
  l’a encore essayée sur un ordinateur 32 bits.

### For developers

- Crate also runs from its code, with Python 3.12 or newer and nothing else.
- `make verify` and `make check-app` check the layers, both languages, the tests and the
  pages. [AGENTS.md](https://github.com/Leon-Barriault/Crate/blob/main/AGENTS.md) is the
  place to start.

[0.1.0]: https://github.com/Leon-Barriault/Crate/releases/tag/v0.1.0

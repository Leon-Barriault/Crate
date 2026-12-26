# Crate

Crate copie des albums de votre propre serveur Plex vers un baladeur MP3 branché
à votre ordinateur. Choisissez un album, appuyez sur un bouton, et il joue sur le
baladeur : dans le bon ordre, avec ses titres et sa pochette.

**English** : [README.md](README.md)

![Les pochettes à gauche. À droite, un baladeur orange est suspendu à son câble, et son écran montre l’album en cours de copie](docs/images/library-fr.jpg)

## Ce qu’il vous faut

- Windows 10 ou 11, avec [Python](https://www.python.org/downloads/) 3.12 ou plus
  récent. Rien d’autre à installer.
- Un serveur Plex avec une bibliothèque de musique.
- Un baladeur MP3 que Windows montre comme un lecteur.

## Installer

1. Obtenez le code : `git clone https://github.com/Leon-Barriault/Crate.git`, ou
   **Code**, **Download ZIP** sur GitHub.
2. Dans ce dossier, exécutez :

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\windows\crate-shortcut.ps1
   ```

3. Ouvrez **Crate** dans le menu Démarrer.

Le [guide](docs/user/fr/guide.md) explique le reste avec des mots simples.

Pour mettre à jour, exécutez `git pull` dans ce dossier et ouvrez Crate de nouveau.

## Ce que Crate fait

- Se connecte à Plex une seule fois et trouve votre serveur tout seul.
- Montre vos albums et vos artistes par pochette, et cherche des albums, des
  artistes et des chansons.
- Copie un album ou une chanson : appuyez sur le bouton, ou glissez la pochette
  sur le baladeur.
- Garde les fichiers originaux, FLAC compris. Un réglage les convertit en MP3.
- Montre tout ce qui se trouve sur le baladeur et la place que cela prend, et
  retire des albums ou des chansons.
- Continue tout seul quand le baladeur a été débranché au milieu d’un album.
- Parle anglais et français canadien.

![La page d’un album aux couleurs de sa pochette, avec un bouton rond pour le copier](docs/images/album-fr.jpg)

## Ce que Crate ne fait pas

Crate ne joue pas la musique, ne copie pas les listes de lecture et ne
synchronise pas le baladeur tout seul. Les baladeurs que Windows ne montre pas
comme un lecteur (MTP) ne fonctionnent pas.

## Votre compte et vos fichiers

- Vous vous connectez sur la page de Plex. Crate ne voit jamais votre mot de
  passe.
- La clé que Plex donne à Crate est chiffrée pour votre compte Windows.
- Crate parle à Plex et à votre serveur, et à personne d’autre.
- Crate supprime seulement les chansons que Crate a copiées. Tout le reste
  demeure sur le baladeur.

## Comment ce projet fonctionne

Crate suit les règles de développement de
[Kids Galaxy Projector](https://github.com/Leon-Barriault/kids-galaxy-projector).
Les documents pour les programmeurs sont en anglais.

| Document | Contenu |
|---|---|
| [AI-DLC.md](AI-DLC.md) | Le cycle : planifier, demander, approuver, construire, et les approbations de Léon |
| [BRANCHING.md](BRANCHING.md) | Branches courtes, demandes de tirage vers `main`, étiquettes de version |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Les couches, et la vérification qui les garde séparées |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Travailler sur le code, et la définition de « terminé » |
| [AGENTS.md](AGENTS.md) | Ce qu’un agent d’IA doit lire avant tout changement |
| [docs/decisions/](docs/decisions/) | Les décisions durables et leurs raisons |
| [UNRELEASED.md](UNRELEASED.md), [CHANGELOG.md](CHANGELOG.md) | Ce qui a changé |

## Licence

[MIT](LICENSE). La police est [Figtree](crate/static/fonts/FIGTREE_LICENSE.txt),
sous licence SIL Open Font. L’apparence s’inspire de Plexamp. Le nom, l’icône et
les dessins appartiennent à Crate, et les albums des images sont inventés. Crate
n’est pas un produit de Plex et n’y est pas affilié.

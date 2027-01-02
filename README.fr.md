# Crate

Crate copie des albums de votre propre serveur Plex vers un baladeur MP3 branché
à votre ordinateur. Choisissez un album, appuyez sur un bouton, et il joue sur le
baladeur : dans le bon ordre, avec ses titres et sa pochette.

**English** : [README.md](README.md)

![Les pochettes à gauche. À droite, un baladeur orange est suspendu à son câble, et son écran montre l’album en cours de copie](docs/images/library-fr.jpg)

## Ce qu’il vous faut

- Un ordinateur avec Windows 10 ou 11.
- Un serveur Plex avec une bibliothèque de musique.
- Un baladeur MP3 que Windows montre comme un lecteur.

## Installer

1. Téléchargez le programme d’installation dans la
   [page des versions](https://github.com/Leon-Barriault/Crate/releases). Celui qui se
   termine par **64-bit** convient à presque tous les ordinateurs. L’autre est pour un
   vieil ordinateur avec Windows 10 en 32 bits.
2. Ouvrez-le et appuyez sur **Installer**. Il ne faut ni administrateur ni autre
   programme.
3. Crate s’ouvre. Vous le trouvez ensuite dans le menu Démarrer.

Windows peut dire qu’il a protégé votre ordinateur, parce que Crate n’est pas encore
signé. Choisissez **Informations complémentaires**, puis **Exécuter quand même**. Là où
le Contrôle intelligent des applications est activé, Windows n’offre pas ce choix, et
Crate ne peut pas encore y être utilisé.

Pour mettre à jour, ouvrez un programme d’installation plus récent. Pour retirer Crate,
utilisez la liste des applications installées dans les paramètres de Windows. Le
[guide](docs/user/fr/guide.md) explique le reste avec des mots simples.

### À partir du code

Avec [Python](https://www.python.org/downloads/) 3.12 ou plus récent, Crate fonctionne
aussi dans son propre dossier :

```powershell
git clone https://github.com/Leon-Barriault/Crate.git
cd Crate
powershell -ExecutionPolicy Bypass -File scripts\windows\crate-shortcut.ps1
```

Cela met Crate dans le menu Démarrer. Pour mettre à jour, exécutez `git pull` et ouvrez
Crate de nouveau.

## Ce que Crate fait

- Se connecte à Plex une seule fois et trouve votre serveur tout seul.
- Montre vos albums, vos artistes et vos listes de lecture par pochette, et
  cherche des albums, des artistes, des chansons et des listes de lecture.
- Copie un album, une liste de lecture ou une chanson : appuyez sur le bouton,
  ou glissez la pochette sur le baladeur.
- Garde les fichiers originaux, FLAC compris. Un réglage les convertit en MP3.
- Copie les paroles synchronisées dans un fichier `.lrc` à côté de chaque
  chanson. Un réglage permet de ne pas le faire.
- Montre tout ce qui se trouve sur le baladeur et la place que cela prend, et
  retire des albums ou des chansons.
- Continue tout seul quand le baladeur a été débranché au milieu d’un album.
- Parle anglais et français canadien.

![La page d’un album aux couleurs de sa pochette, avec un bouton rond pour le copier](docs/images/album-fr.jpg)

## Ce que Crate ne fait pas

Crate ne joue pas la musique et ne synchronise pas le baladeur tout seul. Les baladeurs que Windows ne montre pas
comme un lecteur (MTP) ne fonctionnent pas.

## Votre compte et vos fichiers

- Vous vous connectez sur la page de Plex. Crate ne voit jamais votre mot de
  passe.
- La clé que Plex donne à Crate est chiffrée pour votre compte Windows.
- Crate parle à Plex et à votre serveur, et à personne d’autre.
- De lui-même, Crate touche seulement aux chansons qu’il a copiées. Une autre
  chanson est supprimée seulement quand vous appuyez sur sa corbeille et confirmez.

## Comment ce projet fonctionne

Ces documents disent comment Crate est planifié, construit et publié. Ils sont en
anglais.

| Document | Contenu |
|---|---|
| [AI-DLC.md](AI-DLC.md) | Le cycle : planifier, demander, approuver, construire, et les approbations de Léon |
| [BRANCHING.md](BRANCHING.md) | Branches courtes, demandes de tirage vers `main`, étiquettes de version |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Les couches, et la vérification qui les garde séparées |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Travailler sur le code, et la définition de « terminé » |
| [AGENTS.md](AGENTS.md) | Ce qu’un agent d’IA doit lire avant tout changement |
| [docs/decisions/](docs/decisions/) | Les décisions durables et leurs raisons |
| [UNRELEASED.md](UNRELEASED.md), [CHANGELOG.md](CHANGELOG.md) | Ce qui a changé |

## Communauté

Les questions, les bogues et les idées se signalent dans un ticket GitHub.
Avant une demande de tirage, lisez [CONTRIBUTING.md](CONTRIBUTING.md). Toute
personne qui participe suit le [code de conduite](CODE_OF_CONDUCT.md). Un
problème de sécurité se signale en privé, comme l’explique
[SECURITY.md](SECURITY.md).

## Licence

[MIT](LICENSE). La police est [Figtree](crate/static/fonts/FIGTREE_LICENSE.txt),
sous licence SIL Open Font. L’apparence s’inspire de Plexamp. Le nom, l’icône et
les dessins appartiennent à Crate, et les albums des images sont inventés. Crate
n’est pas un produit de Plex et n’y est pas affilié.

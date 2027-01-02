# Utiliser Crate

<!-- section: start -->
## La première fois

1. Branchez votre baladeur MP3.
2. Ouvrez **Crate** dans le menu Démarrer.
3. Appuyez sur **Se connecter avec Plex**. Votre navigateur s’ouvre.
   Connectez-vous dans cette page.
4. Revenez à la fenêtre de Crate. Vos albums sont là.

Vous faites cela une seule fois. Si vous avez plus d’une bibliothèque de musique,
Crate demande laquelle montrer.

<!-- section: copy -->
## Copier un album

Pointez une pochette et appuyez sur le bouton rond. Vous pouvez aussi glisser la
pochette sur le baladeur, ou ouvrir l’album et appuyer sur **Copier sur le
baladeur**.

Pour copier une seule chanson, ouvrez l’album, pointez la chanson et appuyez sur
le petit bouton au bout de la ligne.

L’écran du baladeur dessiné montre l’album en cours de copie. Vous pouvez ajouter
d’autres albums pendant ce temps. Ils attendent leur tour.

<!-- section: playlists -->
## Copier une liste de lecture

Ouvrez l’onglet **Listes de lecture**. Pointez une liste et appuyez sur le bouton
rond, ou ouvrez-la et appuyez sur **Copier sur le baladeur**. Les chansons
arrivent dans un dossier qui porte le nom de la liste, dans l’ordre de la liste.
Une chanson déjà sur le baladeur comme partie d’un album est copiée de nouveau
dans ce dossier, pour que la liste joue toute seule.

Une liste intelligente est copiée telle qu’elle est à ce moment. Si la liste
change dans Plex, copiez-la de nouveau : les chansons manquantes sont ajoutées,
et celles qui ont quitté la liste quittent le dossier de la liste. Les copies
dans les albums restent.

<!-- section: see -->
## Voir ce qui est sur le baladeur

Le côté droit montre la place qui reste et les albums que Crate a copiés. Dans la
bibliothèque, un petit crochet indique qu’un album est sur le baladeur.

Cliquez sur le baladeur dessiné pour voir tout ce qu’il contient : chaque album,
ses chansons et la place qu’elles prennent. Triez par taille pour trouver ce qui
prend le plus de place. Les chansons que Crate n’a pas copiées sont en bas.

<!-- section: remove -->
## Retirer un album ou une chanson

Cliquez sur le baladeur dessiné. Appuyez sur la corbeille à côté d’un album. Pour
retirer une seule chanson, cliquez d’abord sur l’album, puis appuyez sur la
corbeille à côté de la chanson. Crate demande une confirmation.

Vous pouvez aussi le faire sur la page d’un album de la bibliothèque : pointez une
chanson qui est sur le baladeur, et son crochet devient une corbeille.

Les chansons que Crate a copiées restent sur votre serveur. Vous pouvez donc les
copier de nouveau.

Les chansons que Crate n’a pas copiées ont aussi une corbeille, une par une ou pour
un dossier entier. Crate ne peut pas les ramener, et Windows ne les garde pas dans
sa corbeille. C’est pourquoi le bouton dit **Supprimer pour de bon**. Un fichier de
paroles qui porte le même nom part avec sa chanson. C’est aussi vrai d’une
chanson que Crate a copiée : son fichier `.lrc` part aussi.

<!-- section: format -->
## Choisir le format

Crate copie les fichiers originaux. Si votre baladeur ne les joue pas, ouvrez les
réglages et choisissez **MP3, 320 kbit/s**. Copiez ensuite l’album de nouveau. Les
nouvelles chansons remplacent les anciennes.

<!-- section: lyrics -->
## Copier les paroles

Crate copie les paroles quand Plex a des paroles synchronisées pour une
chanson. Il écrit un fichier `.lrc` à côté de la chanson, avec le même nom.
Beaucoup de baladeurs affichent ces paroles.

Si vous ne voulez pas ces fichiers, ouvrez les réglages et mettez **Copier les
paroles** à **Non**. Les chansons déjà sur le baladeur gardent leurs fichiers
de paroles. Remettez le réglage à **Oui**, et Crate ajoute les fichiers
manquants sans copier les chansons de nouveau.

Quand vous retirez une chanson, son fichier de paroles part avec elle.

<!-- section: unplug -->
## Débrancher le baladeur

Attendez que l’écran montre la place qui reste. Appuyez alors sur **Éjecter**, puis
débranchez le baladeur.

Si le baladeur est débranché trop tôt, rebranchez-le. Crate reprend là où il s’est
arrêté.

<!-- section: update -->
## Mettre à jour ou retirer Crate

Ouvrez un programme d’installation plus récent pour mettre à jour. Votre connexion et vos
réglages restent. Quand Crate copie des chansons, le programme d’installation attend la
fin.

Pour retirer Crate, ouvrez les paramètres de Windows, choisissez **Applications**,
**Applications installées**, et retirez **Crate** à cet endroit. Il demande si cet
ordinateur doit aussi oublier votre connexion à Plex. La musique de votre baladeur reste.

<!-- section: trouble -->
## Quand quelque chose ne va pas

**Le baladeur n’apparaît pas.** Windows doit le montrer comme un lecteur dans
l’Explorateur de fichiers. Certains baladeurs demandent quoi faire sur leur propre
écran. Choisissez « Stockage USB » ou « MSC », et non « MTP ».

**Le serveur ne répond pas.** L’ordinateur où se trouve Plex doit être allumé, et
Plex doit fonctionner. Crate réessaie tout seul.

**Le baladeur ne joue pas les chansons.** Choisissez MP3 dans les réglages, puis
copiez l’album de nouveau.

**Une chanson n’a pas été copiée.** La ligne à droite dit laquelle et pourquoi.
Appuyez sur la flèche ronde pour réessayer.

**Windows dit qu’il a protégé votre ordinateur.** Crate n’est pas encore signé, et Windows
ne sait donc pas qui l’a fait. Choisissez **Informations complémentaires**, puis
**Exécuter quand même**. Téléchargez Crate seulement depuis sa propre page sur GitHub.

**Windows le bloque, sans offrir Exécuter quand même.** Le Contrôle intelligent des
applications est activé. Il ne laisse passer aucun programme sans signature, et Crate
n’est pas encore signé. Laissez cette protection comme elle est, et utilisez Crate sur
un autre ordinateur.

**Autre chose.** Crate note ce qui s’est passé dans ce fichier :
`%LOCALAPPDATA%\Crate\crate.log`. Il ne contient ni mot de passe ni clé.

# Mythodea V2.0 — Mode Survie

Ce document décrit le cycle jouable Survie Est et les règles de conception
du mode Survie. Les fonctionnalités futures restent distinctes des règles
effectivement implémentées.

Il complète [MYTHODEA_SPEC.md](MYTHODEA_SPEC.md), référence du moteur commun.
[REGLES_V2.md](REGLES_V2.md) définit la progression, les étiquettes et le QG.
Les règles non définies ici ne doivent pas être inventées.

Le plateau Survie occupe une partition dédiée montée directement sur `/game`.
L'administrateur crée et monte cette partition manuellement ; le dépôt reste par
exemple dans `/home/cojax/mythodea`, et les homes `/home/j1` et `/home/j2` restent
hors du plateau. Aucun symlink depuis l'ancienne racine, ni partitionnement ou
formatage automatique. La racine et le contrôle du montage sont communs aux modes,
dans `config.py` (voir `MYTHODEA_SPEC.md`, section 3).

`sudo bash bash/reset_survie.sh` détruit volontairement la partie courante : tout
le contenu de `/game`, y compris `.systeme` et les générations, est effacé, sans
supprimer le point de montage. Le script refuse un montage absent ou inadapté,
un sous-montage, un moteur actif, un verrou résiduel ou un gel. Seuls `general*`
sont effacés des homes ; les données personnelles et `.ssh` sont conservées.
Il prépare les racines et permissions, réinstalle la Crypte, puis laisse le moteur
recréer village, fronts et états. Les commandes de préparation et de contrôle
Raspberry figurent dans `TESTS_LINUX_SURVIE.md`.

---

## 1. Périmètre du mode Survie

Le mode Survie Est utilise les généraux, unités, mouvements, combats,
fatigue et sécurité du moteur commun. Il ne constitue pas un second moteur.
Les règles communes sont dans [MYTHODEA_SPEC.md](MYTHODEA_SPEC.md), la
progression et le commandement dans [REGLES_V2.md](REGLES_V2.md).

## 2. Validation du moteur commun

Les tests Linux et la préparation Raspberry Pi sont documentés dans
[TESTS_LINUX_SURVIE.md](TESTS_LINUX_SURVIE.md). Une anomalie affectant une
règle commune doit être corrigée dans le moteur commun, non contournée en Survie.

---

## 3. Boucle initiale du mode Survie

Une nouvelle partie commence par un **tour 0 de préparation**. Ce tour est une
fenêtre d'action normale : les joueurs disposent de la même durée que pendant les
tours suivants, mais aucune force ennemie ancienne n'est encore présente à déplacer.

À terme, un tutoriel guidé sera proposé avant ou pendant cette préparation. Le
joueur pourra le passer.

À l'expiration du tour 0, la résolution normale a lieu : audit unique des actions
joueurs, absence de déplacement ennemi ancien, apparition de la vague 1, combats et
retraites éventuels, calcul du contrôle, rapports et défaite éventuelle. Le tour 1
commence seulement après cette résolution.

La relation entre tour et vague est volontairement décalée : à la résolution du
tour N, les forces ennemies déjà présentes avancent d'abord, puis la vague N+1
apparaît. Une vague nouvellement apparue ne se déplace jamais pendant la résolution
où elle est créée.

Règle de déplacement de base du bot :

- une force ennemie déjà présente avance d'un territoire vers le village à chaque
  résolution de tour si aucune présence alliée active ne bloque son territoire
  d'origine ; ses identités bloquées sont conservées séparément des arrivants ;
- les ennemis déjà au village y restent ;
- si une force ennemie rencontre une force joueuse, le moteur commun résout le
  combat ;
- les survivants ennemis reprennent leur progression à la résolution suivante.

Exception de rattrapage : après les combats et l'application des retraites, les
survivants d'une force dont l'avancée normale a été bloquée par une présence alliée
à l'origine obtiennent une unique tentative si le bot contrôle désormais cette
origine. Une force ayant déjà avancé et une nouvelle apparition n'y ont jamais
droit, même si elles ont rejoint une colonne bloquée. Les identités et positions
sont figées avant chaque déplacement pour éviter une double avance entre territoires.

Le rattrapage peut entrer dans un territoire allié et laisser un contrôle final
`conteste`. Aucun combat supplémentaire n'est déclenché : le conflit sera traité
au prochain cycle normal. Les règles et priorités de combat restent communes.

Le village est le centre et l'objectif défensif de la partie.

Condition de défaite :

```text
controle(village) == bot
        ↓
      défaite
```

L'entrée d'un ennemi dans le village ne suffit donc pas à elle seule : le combat et
la résolution du contrôle ont lieu normalement. La partie est perdue lorsque le
contrôle final du village revient au bot.

---

## 4. Carte Survie

Les noms de dossiers utilisent des minuscules, sans espace ni accent.

Topologie de conception (seul le front Est est jouable ; Nord, Sud et Ouest restent futurs) :

```text
                         nord_4
                            |
                         nord_3
                            |
                         nord_2
                            |
                         nord_1
                            |
ouest_... ---- ouest_1 -- village -- est_1 -- est_2 -- est_3
                            |
                          sud_1
                            |
                          sud_2
                            |
                          sud_3
                         /     \
              branche gauche   branche droite
                 2 territoires  1 territoire
                                 entrée grotte
```

### Nord

```text
village -- nord_1 -- nord_2 -- nord_3 -- nord_4
```

### Est

```text
village -- est_1 -- est_2 -- est_3
```

### Sud

```text
village -- sud_1 -- sud_2 -- sud_3
                               / \
                    2 territoires  1 territoire
                                   entrée d'une grotte
```

Les noms définitifs des territoires des deux branches après `sud_3` restent à
choisir.

### Ouest

```text
village -- ouest_1 -- ouest_2 -- ouest_3
                                  /       \
                             ouest_4     ouest_10
                                |           |
                             ouest_5     ouest_9
                                |           |
                             ouest_6 -- ouest_7 -- ouest_8
```

La contrainte de graphe est :

```text
village - ouest_1 - ouest_2 - ouest_3
ouest_3 - ouest_4 - ouest_5 - ouest_6 - ouest_7
ouest_7 - ouest_8 - ouest_9 - ouest_10 - ouest_3
```

Ainsi, `ouest_3` à `ouest_10` forment une boucle reliée au village par
`ouest_2` puis `ouest_1`.

Le choix exact du chemin automatique du bot à l'intérieur de cette boucle reste à
définir ; il ne doit pas être inventé avant décision de gameplay.

---

## 5. Village

Le village contient des lieux de gameplay propres à chaque joueur.

Structure visible du prototype :

```text
/game/
├── village/
│   ├── clocher/etat_tour.log
│   ├── j1/                         # même structure pour j2/
│   │   ├── garnison/1..4/
│   │   ├── caserne_militaire/
│   │   ├── hotel_de_ville/
│   │   │   ├── journal_du_Toonitruand/vague_0.txt ... vague_N.txt  # N ≤ 10, vagues atteintes
│   │   │   ├── journal_du_veteran/vague_0.txt ... vague_N.txt     # mêmes vagues atteintes
│   │   │   ├── rapport.txt
│   │   │   ├── rapport_activites.txt
│   │   │   ├── rapport_exploration.txt
│   │   │   └── courrier/{envoie_message.txt,reception_message.txt,liste_requetes.txt}
│   │   └── crypte/{grimoire,atelier,recompense}/
│   ├── j2/
│   └── bot/{1,2,3,4,renforts}/      # privé root
├── est_1/
├── est_2/cabane_mysterieuse/       # lieu non militaire, accès selon le camp propriétaire
├── est_3/
├── repli/
└── rapport/
```

La garnison est la zone militaire active du village. Les quatre emplacements `1` à
`4` conservent l'organisation connue du moteur classique. Les généraux conservent
leurs blocs `avant`, `droite`, `gauche` et `arriere`.

La `caserne_militaire/` permet de stocker des généraux présents au village mais non engagés.
Les généraux y restent complets avec leurs blocs et fichiers. Un passage
`caserne_militaire <-> garnison` est une réorganisation interne au village et **ne compte pas
comme un mouvement**. Un général peut donc être placé depuis la caserne militaire dans la
garnison puis effectuer son déplacement normal hors du village pendant le même tour,
si les autres règles de déplacement l'autorisent.

### Prise en charge des zones militaires

`plateau.reparer_structure(configuration)` crée ou répare la garnison, la caserne militaire
de chaque joueur avec son propriétaire Linux et des permissions `700`, ainsi que
les renforts tactiques `renforts/5..20` uniquement sur les territoires extérieurs,
les emplacements extérieurs et les espaces de repli séparés. La réparation ne crée
aucun général et ne touche pas à sa composition. Le village n'a pas de renforts
alliés : sa capacité active est limitée à quatre places logiques communes ;
la caserne militaire conserve les généraux complets inactifs. La colonne du bot conserve
ses renforts privés, sans suppression de troupes.

La découverte et la sécurité utilisent les mêmes descriptions de zones dans
`generaux.py`. La caserne militaire est inspectée pour l'identité officielle, les propriétaires
et les duplications, mais elle ne figure pas parmi les forces engagées.

Les positions persistantes conservent le format `joueur:generalN=territoire`.
Un général en caserne militaire comme en garnison a la position logique `village` ; son
chemin réel permet de retrouver sa zone. Ainsi, la réorganisation interne ne crée
ni mouvement supplémentaire ni fatigue. Les restrictions communes de déploiement,
de retour du repli et de distance restent applicables au déplacement territorial.

Les appels utilisent explicitement le profil retourné par
`config.configuration_mode("survie")`, sans remplacer la configuration globale
classique. Par exemple, `securite.verifier_tous_les_deplacements(configuration)`
audite les joueurs du profil et enregistre positions et fatigue dans les fichiers
communs sous `/game/.systeme`. Le cycle Survie appelle cet audit une seule fois
après la fenêtre d'action ; les contrôles suivants n'en rejouent pas les effets.
L'audit seul ne lance ni cycle de partie ni scan périodique.

### Hôtel de Ville

`plateau.preparer_accueil()` prépare les documents sans créer d'unités ni lancer de
mécanique de requête. Chaque joueur dispose de son Hôtel de Ville séparé.

Le journal du Toonitruand est un tutoriel passif : conseils, commandes, notes et
explications du document validé, personnalisés pour j1/j2 depuis les mêmes modèles
dans `python/textes/journal_du_Toonitruand/`. Il comprend onze textes, de
`vague_0.txt` à `vague_10.txt`. Seul `vague_0.txt` est publié au démarrage, avec une
introduction expliquant la découverte progressive du jeu. Chaque nouvelle vague
publie son fichier après résolution ; les fichiers futurs n'existent pas encore
dans le journal joueur. Une reprise à la vague N complète les fichiers manquants
0..min(N, 10), y compris pendant une fenêtre déjà ouverte. Les anciens conseils
ne sont jamais supprimés ni réécrits. Il n'y a aucun suivi de lecture,
accomplissement, validation ou récompense.

Le Journal du Vétéran coexiste dans `journal_du_veteran/`, avec les mêmes vagues
0..10 et thèmes, sous une forme plus compacte destinée aux joueurs à l'aise avec
Linux. Les modèles texte du dépôt sont la référence courante ; le document Word
d’origine ne prévaut pas sur les corrections de chemins et de mécaniques. Les modèles communs à j1/j2 sont dans
`python/textes/journal_du_veteran/` ; leurs commandes portent le marqueur
`>>> COMMANDE VÉTÉRAN`. `plateau.preparer_journaux()` applique le même déblocage,
rattrapage et les mêmes permissions aux deux journaux, sans remplacer les conseils
déjà présents du Toonitruand.

La vague 5 présente les combats avec plusieurs généraux, la vague 6 la Crypte,
la vague 8 `info/ordre_surnombre.txt` (1 : retraite admissible, 2 : continuer).
Les vagues 9 et 10 créent réellement les équipements des unités dans une zone
d’entraînement. Les commandes distinguent bien le home de la caserne militaire.
Les commandes internes des trois recettes du village restent dans les fichiers texte du grimoire. La publication du
texte pédagogique est indépendante de l'audit moteur de l'entraînement et du
rappel vers le home, défini dans la section du prototype jouable.

`rapport.txt` est une copie du rapport court commun, préparée après finalisation
du bilan puis publiée avec la génération du village. La génération commune reste
la seule source de vérité. Une reprise administrative republie la même copie sans
relancer le moteur. Avant le premier bilan, le fichier indique qu'aucun tour n'est
terminé. Une ouverture de tour conserve le dernier bilan.

`rapport_exploration.txt` donne l'état du plateau après la dernière publication,
avec une visibilité complète commune aux deux joueurs et un rendu distinct pour
chaque destinataire. Il montre les cinq territoires du prototype, leur contrôle,
les propriétaires, les noms d'affichage, les effectifs et compositions par bloc.
Le home reste exclu. Garnison, caserne militaire, récompenses Crypte et forces en attente
sont distinguées ; seuls les quatre emplacements actifs déterminent le contrôle.
Le village n'a pas de renforts alliés 5..20. Le repli reste hors combat. Un territoire
contesté par rattrapage affiche les deux camps sans provoquer de nouveau combat.

La photographie initiale est prise sous gel bref, avant ACTIONS du tour 0.
Ce gel technique initial est silencieux : aucune annonce de préparation du rapport
ni de gel temporaire ne précède le message de bienvenue. Les annonces et gels
de capture et de publication des résolutions ordinaires restent inchangés.

Les généraux joueurs et ennemis suivent l'arborescence commune : quatre blocs
militaires à la racine, autres éléments dans `info/`. La migration des anciennes
parties et les nouveaux noms publics de fiche sont décrits dans `MYTHODEA_SPEC.md`,
section 5. Les captures privées, publications et reprises conservent cette arborescence.
Les photographies suivantes sont reconstruites après le remplacement complet de la génération,
avant la fin du gel de publication et l'ouverture de CONSULTATION. Les lectures
ne réparent, nettoient ni déplacent rien. Le texte précédent est remplacé, sans
historique ; le fichier reste stable pendant ACTIONS. Ses permissions suivent
celles des documents de l'Hôtel de Ville. Une republication administrative reprend
le même résultat terminé et reconstruit sa photographie sans rejouer la résolution.
Les rapports de combat et le bilan `rapport.txt` gardent leur fonction actuelle.

Le Courrier constitue l'interface joueur ↔ moteur : `envoie_message.txt`
est un brouillon éditable, `reception_message.txt` accueille les réponses et
`liste_requetes.txt` documente les requêtes. Le prototype accepte `FLAG <flag>`
pour les mini-défis, selon le traitement décrit ci-dessous. Le brouillon est
conservé entre les tours et les autres messages ne sont pas exécutés ni effacés.
Aucun lien fonctionnel avec le journal passif.

Dossiers de l'Hôtel de Ville : `root:<groupe_joueur> 750` ; documents du jeu :
`root:<groupe_joueur> 640` ; fichier d'envoi : joueur et groupe joueur, `600`.
CONSULTATION retire temporairement l'écriture ; ACTIONS restaure ces droits.

Au démarrage effectif d'une nouvelle partie, après préparation réussie et ouverture
d'ACTIONS, un message personnalisé est envoyé à toutes les sessions SSH valides de
chaque joueur via le mécanisme TTY direct. Il indique le village, les commandes
absolues de lecture des deux journaux vague 0 (« Débutant » et « À l'aise avec
Linux ») et le Clocher. Une reprise d'une fenêtre existante ne répète pas cette annonce.
L'absence de sessions n'empêche pas le lancement ; l'affichage administrateur reste
inchangé.

### Notifications personnelles

Le bilan `village/<joueur>/hotel_de_ville/rapport_activites.txt` est renouvelé à chaque publication,
préparé en résolution privée et protégé contre lecture adverse et remplacement.
Les erreurs immédiates utilisent l’observateur ACTIONS existant et les terminaux
SSH du seul joueur concerné ; les résultats de fin de tour attendent la publication.
Aucune surveillance supplémentaire n’est lancée. Les permissions, événements et
limites de ces alertes sont décrits dans `MYTHODEA_SPEC.md`, section 15.

### Clocher

Le clocher permet de consulter le temps restant de la fenêtre d'action du tour
courant. Le timer clôt cette fenêtre ; le clocher ne contient pas lui-même la
logique de résolution du tour.

Le fichier `/game/village/clocher/etat_tour.log`, lisible par le groupe allié,
est remplacé atomiquement à chaque actualisation. Il indique `TOUR`, `PHASE`
et `TEMPS RESTANT` pendant les fenêtres temporisées. Pendant la capture, il
indique le gel confirmé et l'opération en cours. Aucun historique de phases
n'est écrit. Le Clocher est exclu de la capture et préservé à publication.

```bash
cat /game/village/clocher/etat_tour.log
watch -n 1 cat /game/village/clocher/etat_tour.log
```

Le Clocher complète l'annonce écrite directement par root sur les terminaux SSH
des joueurs avant le gel. Toutes leurs sessions SSH actives sont recherchées via
`loginctl`. Si le champ `TTY` est vide, le terminal `pts/N` est extrait du nom de
l'enfant `sshd-session: joueur@pts/N` (ou `sshd: joueur@pts/N`) du `Leader`, avec
vérification de l'UID de cet enfant. Chaque `/dev/pts/N` doit être un terminal
appartenant au joueur attendu ; son propriétaire est revérifié après ouverture.
Les liens et autres types de fichiers sont refusés, sans changement de permissions.
Les envois sont terminés avant le gel de capture comme de publication, avec une
courte attente de 0,2 seconde permettant au relais SSH de s'exécuter. Cette attente
ne constitue pas un accusé de réception du terminal distant : la visibilité avant
gel doit être validée sur la machine cible. Une erreur d'écriture bloque le gel ;
les sessions fermées, sans terminal ou avec un terminal non valide sont ignorées.
`wall` n'est pas utilisé. Une seule session SSH principale par joueur suffit ;
aucune autre fonctionnalité de bâtiment n'est requise.

---

## 6. Organisation militaire des territoires

Les territoires conservent l'organisation militaire du moteur classique avec les
emplacements `1`, `2`, `3`, `4` et, dans chaque général, les blocs
`avant`, `droite`, `gauche`, `arriere`.

Le bot dispose lui aussi de cette structure afin de réutiliser le moteur commun au
lieu d'introduire un système de combat séparé.


---

## 7. Objectifs Linux aléatoires

Le mode Survie introduira de petits objectifs Linux inspirés d'un niveau débutant
de Bandit.

Principes déjà décidés :

- plusieurs patterns simples seront disponibles ;
- un pattern pourra être choisi aléatoirement pour une partie ;
- les défis doivent apprendre ou faire pratiquer de vraies commandes Linux ;
- ils doivent rester courts et accessibles ;
- la réussite donne une récompense ou permet une progression dans le jeu ;
- ils ne doivent pas demander de contourner la sécurité réelle du serveur.

Exemples de familles envisagées :

- fichier caché ;
- recherche avec `find` ;
- recherche de contenu avec `grep` ;
- encodage simple comme Base64.

Le premier défi actif est la cabane d’EST_2, décrit plus bas. La sélection
aléatoire entre plusieurs défis et les autres familles restent à définir.

---

## 8. Étiquettes et décision de surnombre

Une impasse territoriale à valeurs nulles suit la décision OFF/OFF ou OFF/DEF
du moteur commun (MYTHODEA_SPEC, section 13). Les retraites alliées requises
réutilisent la file et les réservations existantes, indépendamment du choix
volontaire de surnombre. Une destination occupée par le bot ou indisponible,
un départ du village sans destination et toute retraite bot restent explicitement
non résolus. Les survivants ne sont ni supprimés ni envoyés au repli et continuent
à compter pour le contrôle tant que leur retraite n'est pas acceptée.

Les anciens ordres de combat de `ordre.txt` ont été retirés en v2.0.
La progression, les étiquettes actives, le QG et les bonus globaux relèvent
de [REGLES_V2.md](REGLES_V2.md).

Le fichier `ordre_surnombre.txt` reste utilisé exclusivement pour les
décisions de retraite ou de poursuite dans le mode Survie. Il ne doit pas
être confondu avec les anciens ordres de combat.

La fuite volontaire avant ou pendant un combat est reportée à la v2.1 ;
aucun nouveau format de commande ne doit être imaginé pour la v2.0.

---

## 9. Limites de la v2.0 et décisions futures

Le cycle jouable est limité au front Est. Les autres fronts, une économie,
les futures cartes multijoueurs, les nouvelles conditions de victoire et
les mécaniques de fuite volontaire ne sont pas définis ici comme règles actives.
La retraite de surnombre existante conserve son fonctionnement documenté
en section 13.

## 10. Points encore ouverts

La partie Survie ne dispose pas encore d'une condition générale de victoire :
le contrôle final du village par le bot entraîne une défaite. Les futures
règles doivent être décidées explicitement avant toute implémentation.

---

## 11. Premier prototype jouable : front Est

La première implémentation jouable du mode Survie est volontairement limitée au front Est :

```text
repli <-> village <-> est_1 <-> est_2 <-> est_3
```

Le tour 0 est un tour de préparation. Pendant ce tour, les joueurs peuvent créer
leurs généraux selon les règles classiques : un général créé par tour, cinq généraux
générés au maximum par joueur. Pendant ce tour 0, un général ne peut se déplacer que
de son home vers le village.

### Première attribution, entraînement et rappel

Une nouvelle partie attribue automatiquement `/home/j1/general1` et
`/home/j2/general1` sous gel, avant l'ouverture normale d'ACTIONS. Les compteurs
techniques, quotas normaux et positions officielles sont enregistrés. Une relance
d'ACTIONS ne répète pas l'attribution. Un tour zéro prémarqué ACTIONS mais encore
vierge termine son initialisation ; un général détruit ne réutilise jamais son
numéro. Une interruption de préparation reste signalée pour récupération.

Les joueurs créent ou finalisent les unités uniquement dans leur home ou dans
`village/<joueur>/caserne_militaire/generalN`. Les ajouts sont interdits en garnison, sur
les fronts, dans les renforts, au repli et dans la Crypte, y compris sa récompense.
L'atelier pédagogique ne devient pas une zone de recrutement militaire.

L'entraînement en caserne militaire impose d'attendre la publication avant de
quitter sa zone : un général entraîné au tour N puis déplacé est remis au chemin d'origine avec
ses unités, sans fatigue ni sanction de repli. Au tour N+1, il peut partir
normalement. L'interdiction inclut caserne militaire/garnison.
En caserne militaire, tout ajout d'unités impose cette attente, y compris avant un départ
hors du village ; après publication, la réorganisation puis le mouvement normal
redeviennent possibles.

Un général officiellement créé pendant le tour courant ou déjà validé au home
dans l'état précédent peut créer légalement ses unités au home puis accéder
immédiatement au village. Un général vide peut également se déployer.
Ce droit d'accès sans consommation de mouvement territorial est limité à
`home -> village`, y compris ses places et bâtiments autorisés. Aucun déplacement
direct vers `est_1`, `est_2` ou `est_3` n'est autorisé depuis home, même après le
tour 0, et aucune marche forcée ne contourne le village. Les bâtiments valident la présence légale à la clôture après audit.
Les unités ajoutées hors d'une zone autorisée sont supprimées par l'audit privé ;
les unités déjà présentes sont conservées. Chaque refus est expliqué au rapport.

La référence privée `.systeme/unites_actions.json`, décrite dans `MYTHODEA_SPEC.md`,
compare les identités des unités de la génération publiée avec celles de la capture
sous gel. Les renommages ne créent pas de droits et les dates ne servent pas de
preuve. Entre partitions, le rapprochement conserve au plus les effectifs publiés
par type ; le surplus reste un ajout. La publication rend les unités acceptées
disponibles au tour suivant. Une reprise d'ACTIONS conserve la référence ; une
republication ne rejoue pas l'entraînement. Une ancienne partie dépourvue de
référence nécessite une récupération, sans inventaire rétroactif automatique.
Les champs privés `premiers_deploiements` et `rappels_en_attente` enregistrent
respectivement les identités issues de la création moteur et les rappels légaux
constatés par l'audit. Une simple présence physique ou un renommage ne remplace
jamais la validation officielle de l'identité et de sa position. La publication expire ces
marqueurs ; une reprise d'ACTIONS les conserve.

Un général officiel peut être rappelé par `mv` d'une position légale au home de
son propriétaire. L'audit valide l'UID, l'identité et l'origine. Le rappel n'ajoute
ni fatigue ni combat. Le tempo est : tour N rappel, tour N+1 home vers village
uniquement, tour N+2 départ normal vers le front. Pendant le tour du rappel, le
général reste au home jusqu'à la publication complète, même sans aucune nouvelle
unité. Toute tentative de repartir constatée pendant cette attente est refusée,
avec retour au home sans perte d'unités ni sanction de repli.
Un rappel depuis le repli est refusé et le dossier y retourne sans nouveau délai ; l'attente existante est
préservée. Un rappel adverse ou depuis une origine non officielle est refusé.
Un rappel légal permet de renforcer au home ; les nouvelles unités suivent la
même attente d'un tour. En dehors de cette attente de rappel et de l'entraînement,
les déplacements normaux sont inchangés.

L'audit observe les positions de départ et d'arrivée du tour, comme le moteur
commun ; il n'enregistre pas l'historique de toutes les commandes `mv` intermédiaires.

La zone spéciale `repli` fait partie du graphe Survie et est directement reliée au
`village`. Elle conserve des espaces séparés pour les joueurs. Ce n'est pas un
territoire tactique accessible par déplacement volontaire : elle sert aux sanctions
du moteur. Une retraite tactique de surnombre reste sur les territoires tactiques.

### Configuration et propriétaires Linux

Le profil `survie` de `config.configuration_mode()` décrit uniquement le front Est.
Il conserve les racines Linux existantes et distingue :

| Acteur de jeu | Propriétaire et groupe Linux | Camp militaire |
| --- | --- | --- |
| `j1` | `j1:j1` | `allies` |
| `j2` | `j2:j2` | `allies` |
| `bot` | `root:root` | `bot` |

`allies` est un identifiant technique de camp, pas un nouveau compte Linux.
Les joueurs humains restent `j1` et `j2` ; le bot n'est pas ajouté à leur liste de
génération classique. Ses forces sont possédées par `root`, avec des dossiers en
`700` et des fichiers en `600`. Les joueurs ne doivent pas pouvoir modifier les
forces ennemies ; seul le moteur privilégié les crée et les modifie.

Le profil distingue les territoires tactiques (`village`, `est_1`, `est_2`, `est_3`)
des zones spéciales (`home`, `repli`). Le lien `repli <-> village` reste présent
dans le graphe sans autoriser un mouvement volontaire vers le repli.

`--mode survie --afficher-configuration` permet de consulter ce profil sans
modifier le plateau. Le cycle Survie Est est lançable sur un plateau dédié avec
les comptes Linux `j1` et `j2` préparés par l'installation :

```bash
bash bash/start.sh --mode survie
```

`--duree-action` configure la fenêtre en secondes (120 par défaut, 0 pour supprimer
l'attente des nouvelles fenêtres). `--tours` limite le nombre de résolutions de
cet appel. Le groupe `mythodea_allies`, systemd et cgroup v2 sont requis ; la
préparation et les vérifications Linux figurent dans `TESTS_LINUX_SURVIE.md`.
Les fonctions de préparation, d'audit, de vague et de combat restent
appelables séparément. Les identités et fichiers d'état étant communs aux deux
modes, ne pas alterner classique et Survie sur une même partie.

L'ouverture, la résolution directe et le pilote refusent un plateau contenant
encore des territoires ou rapports territoriaux classiques, sans supprimer ces
données. La préparation Survie utilise un plateau dédié, hors des scripts
d'installation/nettoyage classiques. Les chemins, rapports, messages et exemples
produits par le cycle utilisent uniquement les zones du profil Survie ; l'exemple
de consultation en fin de tour pointe vers le rapport du village.

Pour ce premier prototype, les ennemis de l'Est utilisent uniquement les généraux,
unités, blocs et règles de combat classiques. Aucun comportement tactique ou ordre
spécial de bot n'est ajouté. Des ordres propres aux bots pourront être étudiés dans
une version ultérieure.

### Cycle d'un tour

La phase d'action dure **120 secondes (2 minutes) par défaut**, y compris au tour 0.

Un tour comprend une fenêtre d'action joueurs puis sa résolution automatique.
À son expiration : annonce directe sur les TTY SSH, annonce au Clocher, gel réel confirmé de j1/j2,
capture cohérente, puis dégel dès les contrôles finaux terminés. Le minimum
facultatif `--duree-gel` vaut **0 seconde par défaut**. Une valeur positive
ajoute une attente après capture ; elle ne remplace aucun contrôle de sécurité.
Le seuil de sécurité est configurable (`--seuil-capture`), avec une valeur
**provisoire de 120 secondes**, à mesurer sur Raspberry Pi avant validation définitive.
Son dépassement abandonne la capture et exige une récupération administrative.
Le seuil est contrôlé entre les opérations d'E/S ; il ne peut interrompre un appel
noyau bloqué. Les joueurs restent dégelés pendant la résolution privée.

Dans la copie privée, la résolution du tour N suit l'ordre suivant :

1. effectuer l'audit complet des actions joueurs **une seule fois** ;
2. préparer les déplacements des forces ennemies déjà présentes à partir d'un état
   initial, puis appliquer ces déplacements sans qu'une unité puisse avancer deux
   fois à cause de l'ordre du parcours ;
3. effectuer les contrôles de cohérence nécessaires sans nouvelle sanction, fatigue
   ou décrémentation d'attente ;
4. créer entièrement la vague N+1 ; pour le front Est, lorsqu'une vague concerne
   plusieurs territoires, sa matérialisation suit `est_3 -> est_2 -> est_1` sans
   modifier les compositions ni les noms d'affichage produits par `vagues.py` ;
5. identifier les territoires en conflit ;
6. résoudre les combats dans l'ordre
   `village -> est_1 -> est_2 -> est_3` ;
7. pendant ces cascades, préparer et réserver les retraites tactiques admissibles ;
8. après tous les combats, appliquer physiquement les retraites exactement aux
   places réservées ;
9. tenter le rattrapage des seuls survivants bloqués avant combat dont l'origine
   est maintenant contrôlée par le bot, sans nouveau combat ;
10. calculer et sauvegarder le contrôle final, finaliser les rapports et vérifier la
   défaite ;
11. publier les nouveaux inodes sous un second gel court ; en l'absence de défaite,
    ouvrir **CONSULTATION 60 secondes**, puis le tour N+1 avec **ACTIONS 120 secondes**.

Au tour 0, l'étape 2 ne déplace personne parce qu'aucune force ennemie ancienne
n'existe encore ; la vague 1 apparaît néanmoins à l'étape 4.

Une nouvelle vague ne se déplace jamais pendant la résolution où elle apparaît.
Les priorités d'arrivée restent : occupants déjà présents, anciennes forces arrivant
ce tour, puis nouvelles apparitions.

Le timer et la résolution sont deux responsabilités séparées : `minuterie.py`
valide la durée et attend une échéance, sans logique métier. Le pilote appelle la
résolution après cette attente. La durée est configurable par le champ
`duree_phase_action_secondes` du profil ou par `--duree-action`. Les tests peuvent
la neutraliser avec 0 et injecter une horloge ainsi qu'une attente simulées.
`--duree-consultation`/`duree_consultation_secondes` et
`--duree-gel`/`duree_gel_secondes` configurent les deux autres durées, neutralisables
en test. `seuil_capture_secondes` doit rester supérieur au minimum de gel.

### API du cycle, état et reprise

- `survie.ouvrir_tour_survie()` prépare le plateau et les généraux selon les règles
  communes, puis enregistre la fenêtre d'action et son échéance. Un nouvel appel
  sur une fenêtre déjà ouverte conserve cette échéance sans répéter la préparation.
- `survie.resoudre_tour_survie()` capture, résout et publie directement une fenêtre
  ouverte, sans exiger l'expiration du timer d'action. Le gel reste effectif en
  production ; un gestionnaire et des horloges injectés rendent les tests sans
  attente. Il ouvre la consultation, mais pas la prochaine fenêtre d'action.
- `survie.lancer_partie_survie()` pilote les ouvertures, l'attente via
  `minuterie.attendre_jusqua()`, les résolutions et l'affichage des rapports jusqu'à
  la défaite, une interruption ou la limite optionnelle `nombre_tours`. Hors défaite,
  il attend la consultation puis ouvre la fenêtre suivante. À la limite de
  résolutions, la consultation reste persistée pour le prochain appel.

L'état privé `.systeme/cycle_survie.json` contient `tour`, `phase` et, en phase
`actions` ou `consultation`, une `echeance` absolue. Les phases sont `preparation`,
`actions`, `capture`, `resolution`, `publication`, `consultation`, `recuperation`,
`a_preparer` et `defaite`. `generation` identifie la clôture en cours et
`generation_active` la dernière publication validée. Le fichier appartient à `root:root` en
`600` et est remplacé atomiquement. Le format et les transitions sont détaillés
dans `MYTHODEA_SPEC.md`, section 17.

Le verrou privé `.systeme/verrou_cycle_survie` contient le PID et empêche deux
moteurs Survie concurrents, pendant l'attente comme pendant la résolution. Les
API directes d'ouverture et de résolution sont également protégées. Ce verrou
ne remplace pas le gel ni l'isolation par générations.

Une interruption pendant le timer conserve l'échéance : la reprise attend
seulement le temps restant en `actions` ou `consultation`, puis poursuit la
transition prévue. Changer la durée ne réinitialise pas une échéance enregistrée.
Les autres phases interrompues exigent une vérification administrative. Le verrou
est libéré normalement, y compris sur `Ctrl+C` ; après un arrêt brutal, sa présence
reste bloquante jusqu'à vérification et retrait explicite.

### Clôture Linux et générations privées

Les états et la communication technique sont sous `/game/.systeme/` :

```text
.systeme/
├── communication/crypte.sock
├── generations/g<tour>-<identifiant>/
├── cycle_survie.json
├── verrou_cycle_survie
├── gel_survie.json
├── crypte.json
├── crypte_config.json
└── compteurs, positions, fatigue, contrôle et attente de repli
```

Le point masque ce dossier dans un `ls` ou `tree` normal ; l'administrateur peut
l'inspecter avec `ls -a` ou `tree -a`. Ce masquage n'est pas une protection de
sécurité. Le Courrier de l'Hôtel de Ville est indépendant de cette communication.
`.systeme/` et `.systeme/communication/` appartiennent à `root:mythodea_allies`,
en `710` : les joueurs peuvent traverser un chemin connu mais ne peuvent ni lister
ni modifier ces dossiers. La socket est en `660` pour ce groupe. Les états restent
`root:root 600` et les sous-dossiers privés, notamment `generations/`, `root:root 700`.
Les anciennes implantations du dossier technique, du Clocher et de la poste sont
refusées sans suppression ; voir `TESTS_LINUX_SURVIE.md`. La migration des
informations de généraux vers `info/` reste autorisée et distincte.

`cycle_linux.py` contrôle les slices `user-<UID>.slice` de j1/j2 sous `user.slice`
avec le freezer cgroup v2. Il démarre leurs gestionnaires systemd utilisateur afin
que ces slices existent aussi sans session ouverte, vérifie le confinement des
processus et attend `frozen 1` avant copie. Le moteur root doit être lancé depuis
un administrateur distinct, hors de ces slices. Un processus joueur hors de sa
slice, un gel extérieur ou un journal de gel résiduel fait refuser la clôture.
Les comptes joueurs ne doivent pas avoir de privilèges ni de services autorisés
à créer des producteurs hors de ces slices ; voir les prérequis Linux.

Le gel seul bloquerait inutilement les terminaux durant les combats. Les modes
Unix ou ACL seuls laisseraient les anciens descripteurs écrire. Le gel bref permet
la capture cohérente ; les copies indépendantes assurent ensuite la séparation.
Aucun montage, namespace, ACL supplémentaire ou partitionnement automatique n'est utilisé.

```text
/game/.systeme/generations/g<tour>-<identifiant>/
  manifeste.json              capture validée, tour, liste blanche des états
  capture/game/               territoires, repli et états métier
  capture/homes/j1/           entrées general* du home uniquement
  capture/homes/j2/
  travail/                    copie indépendante, modifiée par le moteur commun
  resultat.json               présent seulement après résolution complète
  publication/game/           nouveaux inodes prêts à installer
  publication/anciens/        anciennes entrées retirées du plateau
  publication.json            journal durable de chaque remplacement
/home/.mythodea-publication/g<tour>-<identifiant>/
  nouveaux/j1/ et nouveaux/j2/
  anciens/j1/ et anciens/j2/
```

Ces parents sont `root:root 700`. Les dossiers/fichiers tactiques copiés conservent
leurs UID/GID réels et leurs modes ; l'audit détecte donc encore un mauvais
propriétaire. La copie est physique, vérifiée par SHA-256 et synchronisée sur disque.
Aucun hardlink ni symlink n'est créé ; un symlink ou objet spécial source est refusé.
Un hardlink source est copié comme un fichier indépendant.

La liste blanche des états transférés est `config.ETATS_METIER` : compteurs,
positions, fatigue, contrôle, attente, météo, Crypte et Crypte des plaines,
référence d'unités, défis, progression, soldats, formation, Morgue et capacités
d'unités. Se référer à cette constante pour les noms exacts des fichiers.
Le cycle vivant, les verrous, générations, journaux de récupération, rapports et
Clocher sont exclus. Le marqueur local du résolveur dans `travail/.systeme/` n'est
jamais publié. Le moteur commun utilise le contexte privé `config.racines_generation()`.

La publication prépare les copies avant le second gel, journalise chaque retrait
et installation, puis valide `generation_active` seulement après toutes les
opérations. Elle n'est pas une transaction atomique couvrant plusieurs dossiers :
le gel empêche les joueurs d'observer les remplacements partiels, et une panne
laisse un journal à examiner. Chaque renommage reste sur un même système de
fichiers ; le staging des homes est séparé pour permettre une partition dédiée
montée sur `/game`, sans automatiser sa création.

Les homes `/home/j1` et `/home/j2` eux-mêmes restent aux joueurs. Seules les
entrées réservées au jeu `general*` sont remplacées ; `.ssh`, les fichiers personnels,
le shell et l'historique ne sont pas touchés. Un ancien FD ou cwd continue de viser
les anciens inodes, sans effet sur la capture ou la nouvelle génération.
Le hook Bash rafraîchit le cwd vers le même chemin logique au retour à l'invite,
ou revient au home si le chemin a disparu. Il préserve les hooks Crypte et les
commandes personnelles de `PROMPT_COMMAND`. Les anciens dossiers retirés passent
à root (`500` pour les dossiers, `400` pour les fichiers sans lien physique) avant le dégel pour
empêcher de nouvelles écritures via un cwd conservé. Les copies capture/travail
conservent les propriétaires originaux pour diagnostic et audit. Les liens
symboliques ne sont pas suivis et les fichiers liés physiquement ne sont pas
modifiés, pour préserver leurs éventuelles cibles personnelles hors du jeu. Les FD déjà
ouverts ne sont pas redirigés ; relancer les éditeurs/lectures concernés.
Un éditeur qui
réouvre un chemin absolu vise, lui, la nouvelle génération : consultation n'est
pas une frontière anti-triche absolue.

Pendant consultation, les bits d'écriture des entrées tactiques alliées sont retirés.
À l'ouverture des actions, les modes normaux `700`/`600` sont restaurés sans changer
les propriétaires constatés. Les homes eux-mêmes restent inchangés. Les joueurs
propriétaires peuvent rétablir leurs modes : cette mesure facilite la lecture seule,
mais la protection du tour clôturé repose sur la copie privée.

Rapports alliés et Clocher : dossiers `root:mythodea_allies 750`, fichiers `640`.
Le journal technique reste `root:root 600`, comme compteurs, cycle, manifestes,
résultats, verrous et journaux de publication. Les rapports restent hors des
arborescences remplacées, lisibles avec `cat` et `grep`. Le Clocher se suit avec
`watch -n 1 cat /game/village/clocher/etat_tour.log` : chaque remplacement atomique
prépare les droits `640` avant le renommage. `tail -f` reste adapté au suivi des
combats qui conserve son inode, pas au fichier d'état du Clocher.

### Récupération administrative

Les sorties interceptables dégèlent les joueurs dans un `finally`. Après `SIGKILL`
ou une panne, `.systeme/gel_survie.json` indique le PID et les slices concernées.
`survie_admin.py diagnostic` affiche les marqueurs. Après vérification de l'arrêt
du processus, `degeler --confirmer` libère les sessions sans valider le jeu,
sans rétablir les permissions tactiques et sans supprimer le verrou. Le retrait
du verrou est une autre commande explicite ; un PID encore présent bloque ces opérations.

Une publication interrompue peut être reprise par `republier --generation ...
--confirmer` après examen du résultat terminé et du journal. L'outil accepte
uniquement la génération interrompue, conserve les traces précédentes et recrée
la publication depuis `travail/`, sans audit, vague ou combat supplémentaire.
Une capture ou résolution privée incomplète dispose de `rollback --dry-run`, puis
`rollback --confirmer`. L'outil refuse toute trace de publication, tout résultat
terminé, une génération déjà active, une référence ACTIONS incohérente, un état
privé non sûr ou un reçu de progression du tour déjà validé sur le plateau vivant.
Il contrôle les identités et compteurs sans auditer/sanctionner les déplacements
encore en attente. Sous verrou et gel réel, il sauvegarde le plateau et les états
dans `recuperation-<id>/` de la génération interrompue, puis ouvre ACTIONS du même
tour avec une nouvelle échéance. Il conserve la référence d'unités, les profils,
compteurs, ateliers encore présents et réussites privées. Les ateliers déjà
nettoyés et tentatives inachevées closes avant l'interruption restent perdus.
Le point de validation est l'écriture atomique du cycle ; une interruption avant
ce point permet un nouvel essai, après ce point le lancement reprend ACTIONS.
Un résultat complet reste réservé à la republication sans nouveau combat. Une
publication partielle sans résultat exploitable est refusée : aucune restauration
automatique depuis un état incomplet ou mélange de générations. Aucun merge des écritures tardives.
Les commandes et contrôles exacts sont dans `TESTS_LINUX_SURVIE.md`.

Ctrl+C est différé pendant les opérations critiques de préparation, capture,
résolution, publication et récupération, puis arrête le pilote après leur fin.
Les attentes ACTIONS/CONSULTATION restent interruptibles. Un échec d'annonce SSH
après validation laisse la phase CONSULTATION/DÉFAITE acquise. Les signaux non
interceptables et erreurs réelles conservent la procédure de récupération.

Les générations sont conservées pour diagnostic ; leur purge est administrative,
moteur arrêté, après sauvegarde. Aucun nettoyage automatique ni partitionnement
n'est déclenché par le cycle.

### Identité des ennemis

Les noms canoniques des dossiers des généraux joueurs restent inchangés :
`general1`, `general2`, etc.

Pour les rapports, un général ennemi reçoit un **nom d'affichage** de la forme :

```text
general<vague>_<numero_dans_la_vague>
```

Exemples :

```text
general1_1
general1_2
general13_1
```

Ce nom d'affichage ne doit pas casser les fonctions communes qui valident actuellement
les noms canoniques `generalN`. L'implémentation doit donc séparer l'identité
technique du général de son nom affiché dans les rapports si nécessaire.

La `info/fiche.txt` d'un général ennemi contient en plus :

```text
faction=est
vague=<numero>
nom_affichage=general<vague>_<numero_dans_la_vague>
```

Les généraux des joueurs ne possèdent pas ces champs.

`nom` dans la fiche et le nom du dossier restent `generalN`. Le compteur commun
`.systeme/compteur_general_bot.txt` réserve des numéros techniques jamais réutilisés.
Les positions gardent le format `bot:generalN=territoire`. Le rang d'affichage est
unique dans toute la vague, tous territoires confondus, et reste conservé après
déplacement ou destruction d'autres généraux de cette vague.

### Fonctions disponibles pour la phase ennemie

`vagues.composer_vague_est(numero, aleatoire)` décrit une vague par une liste de
généraux : territoire d'apparition, numéro de vague, nom d'affichage et composition
des quatre blocs (`nombre`, `type`). Cette fonction ne touche pas au plateau.
La source aléatoire peut être fournie pour rendre les tests reproductibles.

`survie.preparer_phase_ennemie(numero_vague, configuration, aleatoire)` réalise
uniquement la progression des anciennes forces puis l'apparition de la vague
demandée, sans déplacer la vague qu'elle vient de créer. Elle ne gère pas le timer,
les combats, le contrôle final, la défaite ou le passage au tour suivant.
Le cycle complet appelle séparément `avancer_ennemis()` puis
`creer_vague_est(numero_tour + 1, ...)`, après l'audit unique, pour intercaler un
contrôle de cohérence. Il n'appelle pas en plus `preparer_phase_ennemie()`, afin
de ne pas déplacer deux fois les anciennes forces.
Les ennemis déjà au village y restent ; les autres avancent d'une seule case,
y compris ceux conservés parmi les renforts.

`survie.inventorier_ennemis()` lit toutes les présences dans les zones communes du
bot, sans nettoyage ni suppression. Les quatre places sont remplies dans l'ordre
à l'arrivée ; les ennemis supplémentaires vont dans `territoire/bot/renforts/`.
Cette zone reste privée (`root:root`, dossiers `700`, fichiers `600`) et fait partie
de la recherche des identités. Elle contient la suite mobile de la colonne ennemie.
Après l'affrontement territorial (frontal puis rangé), les premiers renforts vivants
remplissent immédiatement les places libres, avant le choix de retraite.
Cette remontée ne lance pas elle-même un nouvel affrontement.
`survie.resoudre_cascade()` enchaîne les affrontements communs selon les choix
individuels des alliés, sans lancer de cycle de partie.
L'audit des joueurs conserve les positions officielles du bot.

Le fichier privé `bot/renforts/ordre_arrivee.txt` conserve l'ordre d'arrivée des
renforts, un nom technique `generalN` par ligne. Un général arrivé plus tard rejoint
la fin, même si son numéro technique est plus petit. En l'absence d'historique
(anciennes forces préparées sans ce fichier), les noms non enregistrés sont repris
par numéro technique croissant. Ce fichier n'est pas un ordre de joueur.

---

## 12. Progression des vagues Est

La vague 1 sert d'échauffement : un général de 5 unités apparaît sur chacun des trois
territoires `est_1`, `est_2` et `est_3`.

Pour chaque général aléatoire, le nombre d'unités est réparti aléatoirement entre
`avant`, `droite`, `gauche` et `arriere`. Chaque bloc non vide reçoit un seul type
d'unité aléatoire, commun à toutes ses unités. Les blocs sont donc valides dès la
création et les effectifs annoncés sont conservés, sans nettoyage de blocs mixtes.
Les compositions imposées (mono-type ou cavalerie à l'avant) restent respectées.

Ensuite :

- vague 2 : 1 général de 10 unités aléatoires, au fond du front Est ;
- vague 3 : 1 général de 15 unités aléatoires ;
- vague 4 : 2 généraux de 10 unités ;
- vague 5 : vague Boss ;
- vague 6 : base + 1 général de 20 archers, répartition aléatoire ;
- vague 7 : base + 1 général de 20 piquiers, répartition aléatoire ;
- vague 8 : base + 1 général de 20 unités d'un même type choisi aléatoirement,
  répartition aléatoire ;
- vague 9 : même principe mono-type, avec apparition au territoire du fond et au
  territoire du milieu ;
- vague 10 : vague Boss, base + 1 général complet aléatoire.

À partir de la vague 6, la **base** est d'abord constituée d'un général complet
aléatoire.

Les vagues suivantes reprennent le pattern 6 à 10 par groupes de cinq :

- vagues 11 à 15 : base = 2 généraux complets aléatoires ;
- vagues 16 à 20 : base = 3 généraux complets aléatoires ;
- vagues 21 à 25 : base = 4 généraux complets aléatoires.

Ainsi, par exemple, la vague 13 correspond au pattern de la vague 8 :
deux généraux complets aléatoires de base + un général mono-type complet.

À partir de la vague 26, chaque nouvelle vague fait apparaître quatre généraux
complets aléatoires sur **chacun** des territoires `est_1`, `est_2` et `est_3`,
soit douze généraux par vague, jusqu'à la fin du prototype Est. Ce régime s'applique
également aux numéros divisibles par cinq à partir de cette étape.

Toute vague Boss, c'est-à-dire une vague dont le numéro est divisible par 5, apparaît
sur tous les territoires Est prévus pour le front à ce stade. La présence d'ennemis
plus anciens sur ces territoires n'annule pas l'apparition de la vague.

La composition d'une vague Boss est **répétée intégralement sur chaque territoire
concerné**, et non répartie entre eux.

Ainsi, pour la vague 5 :

```text
est_1 : 1 général complet aléatoire + 1 général avec 20 cavaliers à l'avant
est_2 : 1 général complet aléatoire + 1 général avec 20 cavaliers à l'avant
est_3 : 1 général complet aléatoire + 1 général avec 20 cavaliers à l'avant
```

La vague 5 fait donc apparaître six généraux au total.

---

## 13. Surnombre et renforts

Le mode Survie accepte qu'un territoire contienne temporairement plus de généraux
ennemis que le moteur classique n'en engage simultanément. Ce surnombre est une
difficulté normale du mode contre l'ordinateur, pas une erreur à corriger en
supprimant des troupes.

Un affrontement utilise d'abord au maximum le nombre de généraux actifs autorisé par
le territoire. Lorsque cet affrontement est terminé, les ennemis encore présents sur
le territoire peuvent entrer comme renforts.

La priorité générale lors d'événements simultanés est :

1. forces déjà présentes sur le territoire ;
2. forces déjà présentes sur la carte et arrivant ce tour ;
3. nouvelles apparitions / nouveaux spawns.

Cette priorité ne dépend jamais de l'ordre de lecture `j1` / `j2`. Les occupants
déjà présents gardent leur position. Les renforts ennemis présents remontent dans
les places libres avant les nouveaux arrivants. Les
généraux qui ne peuvent pas être engagés immédiatement restent **physiquement présents
sur le territoire** comme renforts. La limite de quatre concerne donc l'engagement
simultané, pas la présence totale sur le territoire. Aucune troupe n'est supprimée
pour résoudre le surnombre.

`bot/renforts/` représente la suite de la colonne présente sur le même territoire.
Son ordre logique est : positions actives `1 -> 2 -> 3 -> 4`, puis renforts dans
leur ordre d'arrivée. Quand des places sont libérées après un affrontement, les
premiers renforts encore vivants y remontent immédiatement dans l'ordre des places
libres. Les survivants actifs conservent leurs emplacements.

Exemple : quatre actifs et six renforts ; les quatre actifs sont détruits, puis le
joueur fuit. Les quatre premiers renforts deviennent actifs et les deux derniers
restent dans `renforts/`. Au tour suivant, les six généraux avancent ensemble.
Aucun renfort n'est laissé sur le territoire précédent. Une colonne non réduite
peut ainsi atteindre le village avec de nombreux renforts ; les affrontements
successifs sont pris en charge par la résolution en cascade.

Le joueur doit pouvoir choisir à l'avance s'il reste pour affronter ces renforts.

Chaque général joueur possède donc un fichier séparé des ordres classiques :

```text
ordre_surnombre.txt
```

Valeurs :

```text
1 = battre en retraite avant un nouvel affrontement contre les renforts
2 = continuer le combat
```

Règle par défaut :

- hors du village : `1` ;
- au village : `2`.

Hors du village, un général qui fuit rejoint le territoire adjacent valide qui le
rapproche le plus du village. Pour le front Est :

```text
est_3 -> est_2
est_2 -> est_1
est_1 -> village
```

Au village, il n'y a pas de retraite automatique. Le départage entre plusieurs
routes équivalentes sur une future carte reste à définir.

Le fichier appartient au général. Son choix est conservé lorsque le général se
déplace. S'il est supprimé, le moteur le recrée au scan suivant avec la valeur par
défaut appropriée à sa situation de création.

Le scan utilise la **position actuelle** au moment de recréer le fichier : `2`
dans la caserne militaire ou la garnison du village, `1` dans toute autre zone (home et repli
compris). Il ne remplace pas un choix existant. Une valeur vide ou invalide est
signalée dans les archives administratives et utilise le défaut du lieu, sans réécrire le fichier.
Le fichier appartient au joueur, en `600`, et ne modifie jamais `ordre.txt`.

La retraite tactique de surnombre ne doit pas devenir une téléportation punitive
vers `repli`. Elle recule d'abord d'un territoire vers le village, puis réorganise
les généraux alliés sur le territoire d'arrivée.

Pour cette réorganisation, la colonne alliée utilise des positions logiques :

```text
1..4   = positions actives
5      = renfort 1
6      = renfort 2
...
20     = renfort 16
```

Physiquement, les positions actives restent dans les emplacements habituels. Les
positions `5..20` sont stockées dans une zone `renforts/` propre à chaque joueur,
par exemple `est_1/j1/renforts/5/`. Cette file 1..20 concerne uniquement les
territoires ouverts. Au village, la recherche est limitée à la garnison 1..4 ;
aucune zone de renforts alliés n'est créée. Sans place libre à partir de la
préférence, le général est accueilli dans la caserne militaire privée de son joueur au
village, sans création ni perte de données. Sur les autres territoires, une file
pleine le laisse à l'origine, sans sanction de repli. Une préférence valide 5..20
reste inchangée dans la fiche et conduit donc à la caserne militaire à l'arrivée au village.

La fiche d'un général joueur peut contenir le champ optionnel :

```text
position_surnombre=<1..20>
```

Ce champ n'est consulté que lorsqu'une réorganisation de surnombre/retraite est
nécessaire.

Une valeur vide, invalide ou hors de `1..20` produit un avertissement dans le
rapport et est traitée comme une absence de préférence. La fiche n'est pas
réécrite et cette valeur ne provoque pas de `ValueError`.

Ordre de placement :

1. traiter d'abord les généraux qui possèdent `position_surnombre`, par valeur
   valide demandée croissante ; à valeur égale, les départager par leur position
   logique d'origine croissante ;
2. pour chacun, essayer la position demandée ; si elle est occupée, essayer
   successivement les positions supérieures jusqu'à trouver la première place libre ;
3. traiter ensuite les généraux sans `position_surnombre`, dans l'ordre numérique
   de leur position d'origine avant la retraite ;
4. chacun de ces généraux cherche la première place libre en testant
   `1 -> 2 -> 3 -> 4 -> 5 -> ... -> 20`.

Exemple : un général sans préférence provenant de la position 1 est traité avant
un général sans préférence provenant de la position 4. Un général peut aussi
indiquer `position_surnombre=1` s'il souhaite être prioritaire pour une place active
lorsqu'une retraite arrive sur un territoire peu occupé.

Si deux préférences se chevauchent, le premier général traité prend la place ; le
suivant continue vers la première position supérieure libre. Les positions actives
`1..4` restent partagées logiquement entre `j1` et `j2`.

Par exemple, deux généraux venant de `1` et `3` demandent `5` : celui venant de `1`
essaie `5` en premier ; celui venant de `3` essaie ensuite `5`, puis `6`, `7`, etc.
Une égalité de préférence n'est pas une ambiguïté bloquante.

La retraite n'ajoute pas de fatigue et ne réinitialise pas celle du général.
Les positions officielles doivent rester cohérentes avec le territoire réel. Les
détails de départage qui ne seraient pas couverts par ces règles ne doivent pas être
inventés silencieusement.

Pendant la résolution complète d'un tour, une retraite tactique admissible est
**réservée puis appliquée plus tard**. Au moment du choix, le moteur vérifie la
destination, l'absence de bot actif restant sur ce territoire déjà résolu et la
première place disponible selon la règle `1..20` hors village, `1..4` au village. Les réservations déjà acceptées
comptent comme des places occupées.

Si aucune destination ou place valide n'existe, le général reste engagé normalement.
Si la retraite est acceptée, le général est considéré comme en cours de fuite et
doit être exclu de toutes les relectures de combat suivantes, même si son dossier
physique n'a pas encore été déplacé. Après la résolution de tous les territoires,
les retraites acceptées sont appliquées exactement aux places réservées, sans refaire
un placement différent.

Si le général désigné QG fait partie des retraites acceptées, ses bonus et malus
globaux disparaissent **dès l'acceptation**, avant le prochain affrontement et
avant le déplacement physique, immédiat ou différé. Cette désactivation est
définitive pour la bataille territoriale : aucun autre général, Messager ou
renfort ne restaure les effets ni ne devient automatiquement QG. Les effets
personnels des autres généraux et le QG adverse restent actifs. Une retraite
refusée conserve le soutien. Cela ne crée aucune fuite volontaire avant ou
pendant le combat, réservée à une décision de v2.1.

Une retraite finale ne doit jamais recréer un territoire contesté ni déclencher un
second combat. La remontée automatique des renforts **alliés** vers `1..4` n'est
pas définie ici et n'est pas déclenchée implicitement par la lecture des forces ou
la cascade.

### Séquence d'une cascade

1. Résoudre l'affrontement initial avec le moteur commun, sans consulter le choix
   de surnombre pour interrompre cet affrontement.
2. Remonter les premiers renforts vivants dans les places libres, dans leur ordre.
3. Relire les forces ; s'il reste des alliés et des ennemis, et que des renforts
   viennent de remonter, lire le fichier de chaque général allié survivant.
4. Hors village, pour ceux qui ont choisi `1`, préparer la retraite vers le voisin
   rapprochant le plus du village. Le territoire de destination a déjà été résolu
   grâce à l'ordre `village -> est_1 -> est_2 -> est_3`. La retraite n'est acceptée
   que si aucun bot actif n'y reste et si une place peut être réservée
   (1..20 hors village, 1..4 au village).
   Ceux qui ont choisi `2` restent. Au village, aucun général ne part
   automatiquement, même si son fichier contient `1`.
5. Exclure les retraites acceptées des relectures de combat suivantes, sans encore
   les déplacer physiquement ; relancer le moteur si les deux camps ont encore des
   combattants non exclus. Les pertes précédentes restent sur disque.
6. Répéter la remontée et la consultation avant chaque nouvel affrontement.
7. Après la résolution de tous les territoires du tour, appliquer physiquement les
   retraites réservées aux destinations et places déjà décidées.

La cascade s'arrête si les ennemis ou les alliés non exclus sont éliminés, si tous
les alliés survivants ont une retraite acceptée, ou si aucun renfort n'a été promu
pour un affrontement supplémentaire. Elle ne contourne pas les limites de sécurité
du moteur commun. Les identités techniques, vagues, noms d'affichage et ordre de
colonne sont conservés. Le départage de routes équivalentes reste non défini et
provoque un refus explicite au lieu d'un choix arbitraire.

L'API est `survie.resoudre_cascade(territoire, configuration, mode_combat="OFF/OFF",
en_cours_de_fuite=None)`. Le cycle complet lui transmet une collection commune de
réservations ; les généraux acceptés sont exclus des relectures suivantes. Les
fonctions communes `mouvements.preparer_retraites_surnombre()` et
`mouvements.appliquer_retraites_surnombre()` séparent réservation et déplacement.
Sans collection, l'appel isolé de cascade conserve les retraites immédiates ; le
cycle complet utilise toujours les retraites différées. Les calculs de combat
restent ceux du moteur commun.

Si la valeur `2` est choisie, des ordres spécifiques au combat en surnombre pourront
être ajoutés ultérieurement. Ils ne font pas partie du premier prototype.

Plusieurs affrontements successifs peuvent donc se produire sur le même territoire
pendant une seule phase de résolution.

Les généraux ennemis conservent leur numéro de vague dans leur fiche et leur nom
d'affichage afin que les rapports puissent distinguer les survivants d'anciennes
vagues des nouveaux renforts.

Certains territoires pourront plus tard limiter le nombre de généraux engagés
simultanément, par exemple à un seul général. Cette capacité de combat est distincte
du nombre total de forces ennemies physiquement présentes sur le territoire.

### Repli comme sanction

Le repli suit les sanctions communes de [MYTHODEA_SPEC.md](MYTHODEA_SPEC.md),
section 9, avec le village comme point de retour : attente de
`ceil(distance_de_retour / 2)` tours, décrémentée une seule fois par audit.
Il ne remplace jamais une destination tactique indisponible.
Une anomalie au home ou au repli ne crée pas une nouvelle sanction ; les copies
du home restent un bac à sable. Le rappel volontaire depuis le repli est refusé.

---

## 14. Rythme visible des combats

Deux lectures complémentaires sont disponibles, sans modifier la résolution :

- `suivi_combats.log` est conservé sous `/game/rapport/`. Il est renouvelé par
  troncature à chaque publication en gardant son inode pour `tail -f`. Le plan
  privé durable précède la troncature ; sa reprise peut répéter cette étape
  tant qu'aucun événement n'a été écrit. Ensuite, le préfixe exact des octets
  déjà diffusés permet la reprise, même au milieu d'un caractère UTF-8.
- `replay /game/rapport/territoires/est_1.txt` permet une relecture à la demande
  dans le terminal courant. `export MYTHODEA_DELAI=0.5` règle la pause par ligne,
  `0` la neutralise et Ctrl+C interrompt la lecture.

Le suivi conserve le territoire devant chaque ligne et exclut les territoires
sans affrontement. Il présente les généraux, les forces initiales, les chocs,
les manœuvres puis le résultat et le récapitulatif de chaque affrontement.
Les tableaux territoriaux gardent leur forme. La météo n'est jamais diffusée.
Les sorties privées ne deviennent accessibles qu'à publication.

`replay` est une fonction Bash chargée par le profil installé avec la Crypte ;
les nouvelles connexions SSH la reçoivent automatiquement. Elle utilise les droits
du joueur, sans sudo, et isole son trap Ctrl+C dans un sous-shell. Elle ne modifie
ni DEBUG, ni PROMPT_COMMAND, ni les hooks Crypte du shell parent. Une lecture
pendant une recette reste une commande supplémentaire : les règles de la Crypte
s'appliquent normalement. Le fichier ouvert reste celui du début de la lecture ;
relancer la commande après publication pour consulter le nouveau tour.

L'alternative offre choix du moment, vitesse individuelle et répétition, sans
second terminal. Elle demande une action du joueur et n'assure pas de diffusion
commune automatique. Le suivi moteur est donc conservé : sa suppression pourra
être décidée après essais SSH. Les délais restent neutralisables dans les tests.

---

## 15. Coopération j1 / j2

Les dossiers Linux de `j1` et `j2` restent séparés pour préserver les permissions,
mais les positions militaires numérotées `1` à `4` sont **partagées logiquement
entre les deux joueurs alliés**.

Cette règle s'applique aux territoires extérieurs et à la garnison du village.

Exemple valide :

```text
j1/1/general1
j2/2/general1
j1/3/general2
j2/4/general2
```

Exemple invalide :

```text
j1/1/general1
j2/1/general1
```

Deux généraux alliés ne peuvent donc pas occuper simultanément le même numéro
d'emplacement, même s'ils se trouvent dans des dossiers joueurs différents.

En cas de collision entre `j1` et `j2` sur le même numéro, **les deux généraux sont
envoyés au territoire `repli`**.

Les joueurs doivent donc communiquer pour répartir leurs généraux entre les quatre
positions communes.

Au village, `j1` et `j2` possèdent chacun une `caserne_militaire/` séparée. La caserne militaire
n'est pas une position de combat et n'entre pas dans la règle des quatre emplacements
partagés.

### Forces communes et combat

`generaux.lire_generaux_territoire(territoire, configuration)` conserve une lecture
par propriétaire de jeu (`j1`, `j2`, `bot`). Chaque général garde son champ `joueur`,
son nom technique, son chemin réel, son emplacement, sa fiche, ses choix et ses blocs.
Son champ `camp`, ajouté uniquement en mémoire, vient du profil.

`regrouper_forces_par_camp()` puis `lire_forces_territoire()` fournissent une vue
commune des quatre positions alliées, indépendante du propriétaire. Un emplacement
déjà occupé n'est jamais écrasé pendant ce regroupement : une collision encore
présente signale que l'audit préalable n'a pas été réalisé.

Pour les batailles préparées à cette étape, les emplacements ennemis sont lus dans
`territoire/bot/1` à `territoire/bot/4`, y compris au village. Les garnisons et
réserves spécifiques aux joueurs restent sous leurs dossiers séparés. Aucune
génération de bot n'est effectuée par ces appels. La résolution territoriale remonte
les renforts après l'affrontement, sans les engager dans un combat supplémentaire.
Les forces ennemies préparées doivent conserver leur propriétaire Linux `root`.

Les fonctions communes `resoudre_attaque_frontale()`, `resoudre_combat_range()`,
`resoudre_combat_v15()` (OFF/OFF) et `resoudre_combat_off_def()` acceptent le profil
Survie. Elles choisissent les généraux dans l'ordre des positions, relisent les
forces après les pertes et transmettent les généraux réels au même moteur de duel.
La fatigue et la destruction restent rattachées à `joueur:generalN`, jamais à
`allies:generalN`. Les données de résultat conservent propriétaires et camps ; les
libellés des rapports identifient les propriétaires réels des généraux alliés.

Le contrôle territorial est calculé selon les unités des forces engagées :

| Présence | Contrôle |
| --- | --- |
| Alliés seuls | `allies` |
| Bot seul | `bot` |
| Aucune unité | `neutre` |
| Alliés et bot | `conteste` |

La caserne militaire reste exclue de ces forces. La sauvegarde conserve le format
`territoire=controle`. Ces fonctions ne déclenchent ni défaite globale, ni nouvelle
vague, ni nouveau tour : ces responsabilités appartiennent au cycle de `survie.py`.

---

## 16. Crypte V0.1

La Crypte est une mécanique pédagogique Linux du mode Survie, avec trois recettes :
`ame_et_lie_poulin` et `har-chez-moi` (quatre lignes), puis `pic-nic` (six lignes).
Elle ne dépend pas des futurs dieux ou manuscrits.
Chaque joueur dispose de :

```text
village/<joueur>/crypte/
├── grimoire/
│   ├── recette1.txt
│   ├── recette2.txt
│   └── recette3.txt
├── atelier/
└── recompense/
```

Le grimoire du village contient trois fichiers texte lisibles avec `cat` et `less`, sur le terminal
du joueur. L'atelier est entièrement jetable : aucun document personnel ne doit
y être conservé. `recompense/` est une zone de récupération inactive, distincte
de la garnison, de la caserne militaire et des renforts tactiques.

### Recette et observation

Dans son Bash normal, pendant ACTIONS, le joueur exécute une commande par ligne :

```bash
cd /game/village/j1/crypte/atelier
crypte_commence
mkdir appel
touch appel/cavalerie
cp appel/cavalerie appel/offrande
mv appel/offrande appel/poulin
crypte_fin
```

La seconde recette exerce la lecture, la redirection, le pipe et le filtrage :

```bash
crypte_commence
lsblk > a.txt
cat a.txt
cat a.txt | grep "NAME"
grep "NAME" a.txt
crypte_fin
```

La troisième recette met en évidence l'évolution des permissions :

```bash
crypte_commence
touch rempart
ls -l rempart
chmod 660 rempart
ls -l rempart
chmod 600 rempart
ls -l rempart
crypte_fin
```

Les trois `ls -l` sont trois étapes distinctes, avec leurs sorties visibles dans
le terminal. Les permissions initiales dépendent de l'umask ; après `chmod 660`,
elles sont `-rw-rw----`, puis `-rw-------` après `chmod 600`. Le collecteur exige
le nombre d'étapes de la recette choisie, sans limite fixe de quatre étapes.

Pour j2, le chemin d'atelier contient `j2`. La première ligne sélectionne la
recette, sans commande de sélection supplémentaire. Les commandes sont réellement
exécutées par le shell ; les sorties de `cat` et de `grep` restent visibles.
Chaque ligne doit correspondre exactement à la recette, guillemets, arguments,
redirection et ordre compris. Le seul pipeline autorisé est celui de recette2.
Aucune commande supplémentaire entre les marqueurs n'est admise :
`ls`, `clear`, `cd`, autre pipeline, liste avec `;` ou sous-shell invalident la tentative.
Un alias ou une fonction remplaçant une commande attendue est refusé. Chaque
étape requiert la ligne attendue et un code retour nul. La fin prématurée, Ctrl+C
et une erreur de syntaxe ne donnent aucune récompense.

Le contrôle final de recette1 exige uniquement `appel/`, contenant les deux
fichiers ordinaires vides sans lien `cavalerie` et `poulin`. Aucun mode `600`
n'est imposé à ces fichiers d'exercice : la recette ne contient plus `chmod`.
Pour recette2, l'atelier contient uniquement le fichier ordinaire sans lien
`a.txt`, avec le motif `NAME`. Le tableau de `lsblk` dépend de la machine et
n'est pas comparé à un inventaire figé.
Pour recette3, l'atelier contient uniquement le fichier ordinaire vide sans lien
`rempart`, dont les permissions finales doivent être exactement `600`.

Le scanner officiel utilise `DEBUG`, la ligne complète de l'historique Bash en
mémoire et `PROMPT_COMMAND`. Ce dernier relève aussi les erreurs de syntaxe qui
ne déclenchent pas `DEBUG`. Les filtres d'historique sont neutralisés temporairement
et restaurés à la fin ; un historique personnel grand ou illimité n'est pas réduit.
Une ligne produit un événement `before`, puis éventuellement `component` pour
les autres commandes internes, et un seul `after`. Le collecteur vérifie les
deux composants exacts du pipeline sans avancer de deux étapes. `after.status`
contient `$?` et `after.command` contient les codes de `PIPESTATUS`, capturés
dès le retour à l'invite. Le pipeline exige les deux codes `0 0`, même si le
dernier composant a réussi. Les anciens hooks doivent être réinstallés.
La configuration privée `.systeme/crypte_config.json` contient `debut` et `fin`, par
défaut `crypte_commence` et `crypte_fin`. Ces noms doivent être distincts et respecter
`crypte_[a-zA-Z0-9_]+`. Ils ne viennent pas de l'environnement du joueur. Après une
modification administrative, réinstaller les hooks et reconnecter les joueurs ;
le grimoire est actualisé par la préparation du cycle.

`crypte_installer.py` fournit les hooks et le client depuis
`/usr/local/lib/mythodea/` (`root:root`, dossiers `755`, fichiers `644`) et leur
chargement depuis `/etc/profile.d/mythodea-crypte.sh`. Le `.bashrc` joueur n'est
pas la source officielle. Les fonctions sont chargées dans le shell existant,
sans mini-shell ni interprétation de commandes par le moteur.

Le scanner est volontairement contournable par modification du shell ou du PATH.
Il n'est pas une frontière anti-triche. Une observation envoyée au moteur ne
permet jamais de choisir un numéro de général, d'écrire son cooldown ou de rejouer
une attribution. Les fichiers et variables du joueur ne déclarent pas une réussite
officielle : seul le collecteur valide et persiste cette décision.

### Collecteur et persistance

Le pilote `lancer_partie_survie()` héberge un collecteur local en parallèle de
l'attente. Le timer reste indépendant de la logique métier. Les tests peuvent
désactiver uniquement le service socket avec `collecteur_crypte=False` et appeler
directement le collecteur ou la résolution sans attendre.

Le socket est `/game/.systeme/communication/crypte.sock` : dossier
`root:mythodea_allies 710`, socket `root:mythodea_allies 660`. Il reçoit des messages
JSON bornés en taille ; il n'exécute jamais leur texte. L'UID est obtenu par
`SO_PEERCRED`. Le collecteur vérifie aussi l'ascendance du client, l'UID de sa session,
son PID et son instant de démarrage dans `/proc`, ainsi que son répertoire réel.
Une tentative est liée au joueur, à cette session et au tour. Son identifiant
aléatoire et le numéro croissant de chaque événement empêchent le rejeu.

La progression reste en mémoire du moteur ; aucune tentative ouverte n'est reprise
après redémarrage. Une nouvelle tentative remplace l'ancienne sans pouvoir la
continuer. La disparition du processus de session est observée sans dépendre des
hooks EXIT/HUP de Bash. Elle invalide la tentative et nettoie l'atelier.

`.systeme/crypte.json` est un état atomique privé `root:root 600`, avec une entrée
par joueur :

- `dernier_tour` : tour de la dernière réussite acceptée, ou `null` ;
- `a_creer` : identifiant, tour et `recette` (`recette1`, `recette2` ou `recette3`) d'une
  réussite attendant sa matérialisation ;
- `en_attente` : identité technique de la récompense non encore récupérée ;
- `attributions` : historique des identifiants, tours, recettes et généraux attribués.

Les anciennes entrées sans champ `recette` désignent recette1 ; une récompense
historique reste donc une récompense de cavalerie.

Chaque recette a son délai de cinq tours, pour chaque joueur, dans
`derniers_tours`. `dernier_tour` impose toujours une seule réussite par joueur et
tour. `crypte_commence` n'exige pas de sélection : la première commande identifie
la recette. Les disponibilités sont annoncées au commencement ; une recette en
récupération est refusée avec son tour de disponibilité. Un échec ne consomme rien.
Une seule récompense peut attendre, y compris une livraison interrompue.

La migration reconstruit les derniers tours à partir des recettes connues dans
l'historique et des succès en attente. Si la dernière réussite ne peut pas être
rattachée à une recette, le délai est appliqué prudemment aux trois recettes.
Les anciens généraux et leurs identifiants restent inchangés.

### Récompense et cycle sécurisé

L'option B est active au village : `crypte_fin` livre le général immédiatement
après validation officielle. Le joueur peut le déplacer pendant les ACTIONS
restantes vers une place libre du village. Il respecte la préparation initiale ;
une sortie immédiate sur un front est refusée par l'audit commun. La levée effective
de cette restriction est annoncée une seule fois dans le rapport d'activités.

Les compositions et noms d'affichage restent inchangés :

| Recette | Nom physique | Nom affiché | Composition avant/droite/gauche/arrière |
| --- | --- | --- | --- |
| 1 | `amelie_poulinN` | `ame_et_lie_poulin` | 20 cavaliers, 10/5/5/0 |
| 2 | `har_chez_moiN` | `har-chez-moi` | 20 archers, 0/0/0/20 |
| 3 | `pic_nicN` | `pic-nic` | 20 piquiers, 6/7/7/0 |

`compteurs_recettes` attribue un numéro distinct par recette et joueur, jamais
réutilisé après destruction. Les cinq créations ordinaires restent indépendantes.
Les généraux historiques `generalN` ne sont pas renommés.

La transaction est sérialisée avec la fermeture des ACTIONS par `crypte.VERROU` :

1. Vérifier phase, échéance, recette, délai et absence de récompense en attente.
2. Persister le succès accepté et son délai ; réserver le nom dans le journal
   `livraison` de `crypte.json` (`construction`).
3. Construire sous `.systeme/livraisons_crypte/<joueur>/<nom>`, derrière un dossier
   `root:root 700`. Persister les profils et UUID des soldats, préparer les droits
   joueur, synchroniser fichiers et dossiers, puis marquer la réserve `prete`.
4. Enregistrer positions et référence d'unités du seul nouveau général, sans
   revalider les forces modifiées par les joueurs. `creations_crypte` et
   `premiers_deploiements` prouvent sa création dans `unites_actions.json`.
   Enregistrer attribution et attente, puis marquer `enregistree`.
5. Exposer le dossier par `renameat2(RENAME_NOREPLACE)` avec parents ouverts sans
   suivre de liens. Une destination occupée bloque la livraison sans écrasement.
   Supprimer le journal après synchronisation. La réponse confirme alors la livraison.

Une réussite engagée avant l'échéance termine cette transaction ; la capture attend
le verrou. Une demande arrivée après fermeture est refusée avant toute attribution.
Le redémarrage et la capture reprennent les livraisons interrompues : construction
privée idempotente, mêmes profils et UUID enregistrés, aucune reconstruction après
exposition. Si le joueur a déplacé ou supprimé une récompense déjà exposée, elle
n'est pas recréée. Les ambiguïtés d'identité ou de destination bloquent la reprise.

La capture conserve ces états et les forces déjà mobilisées. Le rollback
conservateur garde les succès et délais du plateau vivant. La republication
réutilise le résultat terminé, sans rejouer livraison, progression ou rapport.
La Crypte des plaines conserve ses règles, sa disponibilité et sa livraison privée.
Les anciens succès `a_creer` sans marqueur `immediate` restent matérialisés en
résolution privée. Les notifications d'attribution sont ajoutées au rapport du tour.

Exemple pendant ACTIONS :

```bash
mv /game/village/j1/crypte/recompense/amelie_poulin1 /game/village/j1/garnison/1/
```

La zone d'attente est hors combat et sans recrutement. L'audit constate la
récupération ; un retour ultérieur dans `recompense/` entraîne le repli commun.
Grimoire : dossier root/groupe joueur 750, TXT 640 ; atelier et récompense privés
au joueur, 700/600, sans écriture pendant CONSULTATION. Les états restent root 600.
Le hook Bash actualise le répertoire au retour à l'invite après publication ;
les éditeurs et processus déjà ouverts doivent être relancés.

`survie_admin.py nettoyer-residus --dry-run` inspecte verrou, PID, socket du noyau
et journal de gel. `--confirmer` retire seulement les résidus inactifs vérifiés,
sans modifier le cycle ni effectuer de rollback. Un PID actif, une socket liée,
un objet inattendu, des groupes encore gelés ou une origine ambiguë bloquent la
commande ; les commandes individuelles restent disponibles après diagnostic.

## Mini-défi de la cabane mystérieuse

`defis.py` prépare le premier mini-défi, `cabane_est_2_defi_1`, sur EST_2 :

```text
/game/est_2/cabane_mysterieuse/
├── readme.txt
├── coffre/.sceau
├── archives/
│   ├── registre1.txt
│   ├── registre2.txt
│   └── registre3.txt
└── notes/
    ├── note1.txt
    └── note2.txt
```

Le readme suggère de découvrir un sceau caché, de le lire, de rechercher sa
référence dans les archives et d'envoyer le flag à l'Hôtel de Ville ; il ne donne
pas les commandes. Le sceau contient `SCEAU=NOIR-17`. Chaque registre contient
40 lignes logistiques ; une seule contient cette référence suivie du flag.
Le flag est généré une seule fois par partie, partagé comme solution par les
deux joueurs, et enregistré en privé. Il n'est pas livré dans le code source,
le readme, les notes ou les réponses du Courrier. Seule la ligne
d'archives prévue expose la solution complète dans les documents publics du jeu.

Les deux notes de six lignes décrivent les cataphractaires parthes et leur
combinaison avec les archers montés à Carrhes en 53 av. J.-C. Elles reposent sur
[Plutarque, Vie de Crassus, 24–27](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Plutarch/Lives/Crassus*.html)
et [Encyclopaedia Iranica, Carrhae](https://www.iranicaonline.org/articles/carrhae-harran-town-in-mesopotamia-where-in-may-53-b/).
Elles ne sont pas nécessaires à la résolution du défi.

### Accès du camp contrôlant EST_2

Le contrôle utilisé est celui de `controle_territoires.txt` après publication,
pas la présence instantanée de dossiers déplacés pendant ACTIONS. La correspondance
`groupes_camps` associe un identifiant de camp à son groupe Unix de lecteurs.
En Survie : `allies → mythodea_allies`, dont j1 et j2 sont membres ; aucun groupe
n'est attribué au bot. La politique est indépendante des noms j1/j2 et peut
recevoir d'autres camps joueurs dans un futur profil.

| Contrôle publié | Propriétaire/groupe | Dossiers | Fichiers |
| --- | --- | --- | --- |
| allies | root:mythodea_allies | 750 | 640 |
| bot, neutre, conteste, camp non configuré | root:root | 700 | 600 |

Les états neutre et contesté sont toujours refusés. La cabane est initialement
fermée si aucun contrôle n'est enregistré. `defis.publier_acces()` recalcule ses
droits sous gel après installation du plateau et de ses états, avant dégel,
y compris lors d'une republication. Les reprises et scans pendant ACTIONS ne
modifient pas ces droits. Les fichiers restent administrés par root. La perte
du territoire retire l'accès aux documents publiés ; elle n'efface pas les
connaissances déjà lues ni la progression individuelle d'un défi.

### Scanner et persistance

Le pilote unique `Generations.attendre()` appelle le scanner au début de son
attente ACTIONS puis environ toutes les dix secondes via l'observateur existant
du minuteur. Aucun thread ou processus supplémentaire n'est créé. Aucun scan
périodique n'a lieu pendant CONSULTATION, résolution ou après l'échéance.
Un dernier relevé a lieu sous gel en phase capture, avant copie privée.

Le scanner lit `hotel_de_ville/courrier/envoie_message.txt` de chaque joueur.
Il traite les lignes dont le premier mot est exactement `FLAG`, suivi d'un seul
argument. La lecture est limitée à 64 Kio ; un fichier plus grand ou modifié
durant la lecture attend un prochain relevé. Aucune commande n'est exécutée.
Sous Linux, les ouvertures sont ancrées par descripteurs ; liens symboliques,
hardlinks, objets spéciaux et remplacement des dossiers administrateur sont
refusés. Une violation d'intégrité arrête le cycle selon sa procédure existante.

Le brouillon reste intact. Les réponses sont ajoutées à `reception_message.txt` :
« Flag invalide. », « Ce défi a déjà été validé. » ou validation avec annonce
de la publication en fin de tour, dès que la zone de récompense sera libre.
Le flag n'est pas recopié dans la réponse. Les autres messages sont conservés.

`.systeme/defis.json`, `root:root 600`, contient :

- `flags` : identifiant du défi → solution de la partie ;
- `joueurs/<joueur>/cabane_est_2_defi_1` : `termine`, `recompense_recue`, `general` ;
- `joueurs/<joueur>/courrier` : empreinte SHA-256, date de modification du brouillon,
  et réponse en attente `a_repondre`.

Une relecture inchangée n'écrit rien. Une réécriture identique du joueur peut
recevoir « déjà validé », sans nouvelle récompense. La publication synchronise
la date du brouillon copié pour ne pas confondre une copie moteur avec un envoi.
Les décisions et la réponse en attente sont enregistrées avant les sorties
publiques ; une interruption termine la réponse au prochain relevé, sans
revalider le défi. Une réponse déjà présente en fin de fichier n'est pas ajoutée
une seconde fois. Le verrou du cycle et le verrou partagé avec la Crypte
sérialisent les traitements ; plusieurs sessions SSH ne sont pas plusieurs
consommateurs du scanner.

### Récompense du défi

La validation ne publie aucune fiche d'unité dans le jeu Linux. Le catalogue
`catalogues.UNITES`, partagé avec le simulateur, reste la référence du moteur ;
le site présente les caractéristiques aux joueurs.

Le Bestiaire Linux est retiré. À la préparation des défis, une migration
idempotente retire son ancien dossier vide ou contenant uniquement
`cavalerie_lourde.txt`. Sous Linux les accès sont ancrés par descripteurs,
sans suivre de liens ; les dossiers et fichiers doivent être administrés par
le moteur et non modifiables par les autres comptes. Un contenu inconnu, un
lien ou un objet inattendu provoque un refus pour examen administratif, sans
effacement récursif. Les captures historiques ne sont pas réécrites : une
republication ancienne peut restaurer le dossier, retiré à la préparation suivante.
Les états et récompenses des défis restent inchangés. La bibliothèque
`hotel_de_ville/bibliotheque/tome_du_*`, créée par `crypte.preparer_bibliotheque()`,
est distincte et conservée pour les recettes de la Crypte des plaines.

En résolution privée, après les recettes Crypte, le défi attribue une seule fois
`cavalier_noir`, avec identité canonique `generalN`, hors quota des cinq généraux
normaux. Il contient 20 cavaliers lourds dans `avant/`, zéro dans les autres blocs.
Les dossiers sont `cavalerie_L1` à `cavalerie_L20`, contenant chacun exactement
`cheval`, `armure`, `cuirasse`, `bouclier` et `casque`. La récompense les crée officiellement ; la Forge permet aussi la transformation
de cavaliers avec l’évolution 104 et un séjour valide. La construction manuelle
de cavalerie lourde reste verrouillée.
Il utilise la création commune de la Crypte et sa zone `recompense/`. Si une
recette ou un général occupe cette place, le défi reste terminé mais non livré
jusqu'à libération ; il ne consomme aucun cooldown de recette. La réponse annonce
la disponibilité seulement à la publication effective du général.

L'attribution est enregistrée dans `crypte.json` avec un identifiant stable
`defi:<joueur>:cabane_est_2_defi_1`, puis acquittée dans `defis.json`.
Ces deux états sont capturés et publiés ensemble par le protocole de générations.
Une interruption de résolution exige la récupération habituelle ; une attribution
partielle n'est jamais rejouée silencieusement. Une republication utilise la
génération terminée sans nouvelle création. Réécritures, redémarrage ou perte du
général ne réouvrent pas le droit à récompense. j1 et j2 ont chacun leur attribution.
Les règles de récupération Crypte et le moteur commun restent applicables ; la
représentation et les valeurs de combat sont définies dans `MYTHODEA_SPEC.md`.

La valeur individuelle de combat est centralisée dans `catalogues.UNITES` :
les quatre types historiques valent 5, cavalerie lourde comprise ; les unités
V2 ont leurs propres valeurs. La cavalerie lourde double sa valeur à partir de
15 unités dans Avant. La capacité innée `avant_garde` ajoute 1 au Chevalier
clinquant et à l'Orc assaillant uniquement dans Avant, selon
[REGLES_V2.md](REGLES_V2.md#capacité-innée-avant-garde).
Les bots et joueurs utilisent le même calcul commun.

### Forge, progression, hôpital et École des officiers

Le fonctionnement partagé des bâtiments, des places, des présences à la clôture,
des mémoires, des transformations, des états persistants et de la sécurité
est documenté dans [MYTHODEA_SPEC.md](MYTHODEA_SPEC.md),
section 22, et dans [EVOLUTIONS.md](EVOLUTIONS.md).

Dans le cycle Survie, les formations sont validées avant les combats.
Une bataille territoriale, cascades comprises, ne peut apporter qu'un point
de progression de combat par général personnellement engagé et survivant.
Les retraites différées conservent les compteurs déjà gagnés.

Les sélections `etiquettes_actives.txt` sont figées pendant la bataille,
et le QG/Messager suivent les règles de [REGLES_V2.md](REGLES_V2.md).
Un renfort fige sa sélection à son premier engagement sans recalculer
le soutien global initial. La capture Linux refuse les liens physiques
et symboliques pour les fichiers sensibles.

## Unités zombies — Bouclier vivant et progression

Lors de sa mort définitive, un général joueur dispose d'un unique tirage de
5 % pour réapparaître comme général zombie à la Morgue. Cette transformation
est permanente ; elle crée un cadavre officiel consommable une fois pour fabriquer
un Trop gros zombie. La Morgue ouvre dès la première résurrection zombie.
Chaque niveau gagné **après** la transformation donne naturellement +1 place
dans l'armée et +1 PC, puis une seule récompense de roulette zombie : +1 place
(70 %), +1 PC (10 %) ou apprentissage de Mort-vivant (20 %). Une fois l'étiquette
acquise, les poids deviennent 87,5 % et 12,5 % pour les deux autres récompenses.
La capacité initiale demeure 20 places ; les places déjà acquises des anciens
zombies sont conservées sans gain rétroactif de PC. Les formats persistants,
reçus et règles complètes sont décrits dans `REGLES_V2.md`.
L'acquisition de Mort-vivant conserve les étiquettes ordinaires et dispose d'un emplacement actif
supplémentaire exclusivement réservé à `mort_vivant`, jamais à une étiquette
ordinaire ; les règles de sélection de `REGLES_V2.md` s'appliquent.

Les généraux zombies ne reçoivent aucune nouvelle récompense spécifique ou
supplémentaire des multiples de cinq. Les étendards ne protègent ni les unités
zombies ni le Bouclier vivant ; sa résistance spéciale reste inchangée.

Les généraux zombies et les unités zombies ne bénéficient ni du moral ni des
soins. Les anciennes valeurs de moral et de blessures restent enregistrées,
mais ne permettent aucun sauvetage ni restauration des blessures zombies,
y compris à l’Hôpital et par le Chaman. Les PC et les étiquettes compatibles
restent applicables. Spore (conversion), Propagation (création) et la caserne militaire
territoriale du Bouclier vivant conservent leurs règles spécifiques.

Une armée de général zombie ne peut posséder qu'un seul
`Trop_gros_zombie`. Celui-ci occupe dix places, n'inflige pas de pertes
directes et porte les étiquettes `bouclier_vivant` et `spore`.
Sa réserve de résistance est 250. Durant sa priorité avant le choc initial,
il affronte successivement les blocs adverses : un bloc de puissance effective
P le détruit immédiatement si P est supérieur ou égal à sa résistance R ;
sinon sa résistance devient R - P/4 (valeur rationnelle, sans arrondi).
Les rapports de force intègrent la faiblesse ×2 subie par les Zombies,
sans diminuer deux fois la réserve de résistance du bouclier. La résistance résiduelle est conservée
entre tous les duels du même territoire, puis rétablie à 250 à la fin des combats
territoriaux, si le bouclier existe toujours.

Chaque rencontre du Bouclier vivant avec un bloc adverse applique `spore`,
même lorsque le bouclier est détruit : parmi les soldats adverses réellement
présents, le moins expérimenté est transformé en Zombie (tirage aléatoire à
égalité), conserve son identité et rejoint le plus gros bloc zombie compatible.
L'affrontement ne tue pas directement d'autres soldats adverses.
Les Zombies ordinaires attaquent ensuite un bloc présentant une possibilité
favorable d'affrontement ; à défaut, les positions identiques prévalent, puis
une autre cible vivante. Le Bouclier reprend ensuite contre les survivants.
S'il meurt, le moteur reprend le déroulement normal du combat, sans rejouer
sa phase prioritaire. Si aucun Zombie combattant ordinaire ne subsiste, le bouclier
disparaît et son général est vaincu.

Après chaque affrontement d'un bloc de Zombies ordinaires non décimé,
`propagation` crée ceil(pertes adverses/2) Zombies dans ce bloc. Les débordements
temporaires dus à `spore` ou `propagation` ne sont régulés qu'après l'ensemble
de la résolution territoriale : les créations de ce territoire sont supprimées
en premier et les soldats historiques sont préservés.

**Précision validée :** Propagation et Spore sont sans effet entre Zombies.
Lorsque deux généraux zombies adverses possèdent chacun un Bouclier vivant,
les deux Gros zombies s'ignorent, et les autres Zombies combattent selon les
règles ordinaires, sans intervention de Spore ni de Propagation entre eux.
L'étiquette `infatigable` n'a pas encore d'effet activé.

# Mythodea V2 — Cohérence des règles

État au 2 décembre 2026. Reprise depuis le moteur `2060ee1` sur `v2.0`.
Le moteur des nouvelles règles est déjà commité et poussé par le propriétaire.
Le simulateur maintenu dans `Mythodea_web` est adapté et synchronisé sur ce
commit. À cette reprise, le checkout web est déjà sur `main`, base `c045645`
(le reflog montre un passage de `refonte-public-v2` à `main` avant la reprise).
Aucun changement de branche ni fusion n'a été effectué pendant ce travail.
Les corrections de tests, formulaire et documentation de cette reprise restent
dans les espaces de travail, sans nouveau commit ni publication.

## Livré

- `avant_garde` est une étiquette innée du Chevalier clinquant et de l'Orc
  assaillant. `combats.valeur_base_bloc()` applique +1 seulement dans Avant,
  sans PC ni rang. Les champs `valeur_avant` sont supprimés ; les résultats
  restent 5/6 et 6/7. Aucun ajout aux listes d'apprentissage ou de sélection.
- Le Bestiaire Linux n'est plus créé et la validation du défi ne génère plus
  de fiche. Son texte et son exemple sont retirés. Une migration bornée retire
  le dossier historique vide ou sa seule fiche connue ; tout contenu inconnu,
  lié, non ordinaire ou non administré par le moteur est préservé avec refus
  explicite. Sous Linux, les accès sont ancrés par descripteurs.
- Le défi conserve ses flags, décisions privées, réponses, attribution unique
  de cavalerie lourde et règles de publication/reprise. Les livres de
  `hotel_de_ville/bibliotheque/tome_du_*` et le catalogue moteur sont conservés.
- Les refus de retraite déjà prononcés (ennemi à destination, manque de place,
  impasse sans destination), avertissements de placement et suppressions de
  copies supplémentaires sont maintenant expliqués au propriétaire dans son
  rapport d'activités. Aucun changement de sanction ou de calcul de retraite.
- Les spécifications concernées et les tests sont adaptés. Une phrase périmée
  disant que tous les types d'unités valent 5 est corrigée.

## Décisions validées et implémentées

### Cruelle

`combats.seuil_cruelle_atteint()` exige **5 unités innées cruelles dans l'armée
du seul général émetteur**, tous blocs confondus. Aucun cumul entre généraux.
Pour le QG, seule son armée compte. Le seuil est vérifié au début de chaque
affrontement entre deux généraux ; `effets_moral_duel()` fige le malus pendant
tout cet affrontement, puis le réévalue au suivant. La formule demeure
`PC × 1/2 × rang` points de pourcentage retirés au moral utilisé pour les
sauvetages, avec fractions exactes et plancher zéro. Le QG combattant ne reçoit
pas une seconde application de son malus global.

Les PC et rangs globaux du QG conservent leur instantané territorial ; la
condition d'effectif est recalculée à chaque duel sur le QG identifié au départ.
Destruction et retraite acceptée retirent toujours ses effets globaux.
Les Sauvageons, Orcs assaillants, Orcs archers et Chamans contribuent au seuil.
Les tests vérifient 4/5/6 unités, plusieurs blocs et types, pertes en cours de
duel, réévaluation au suivant, PC nuls, sélection inactive, fractions, Messager,
absence de cumul et de double application. Les suites existantes couvrent
également renforts, destruction et retraite du QG.

### Progression du général zombifié

Chaque niveau après zombification donne naturellement **+1 place et +1 PC**,
puis exactement une roulette : +1 place (70 %), +1 PC (10 %) ou apprentissage
de Mort-vivant (20 %). Si Mort-vivant est acquis, les poids restants sont
renormalisés : 87,5 % place et 12,5 % PC. Aucun gain de moral, palier ordinaire,
QG ni nouvel étendard ; l'emplacement spécial reste réservé à Mort-vivant.

`places_zombie` persiste la capacité supplémentaire réellement acquise. Un
ancien profil sans ce champ est initialisé à `2 × niveaux_zombie` sans tirage,
sans perte de places ni PC rétroactifs. La migration est sauvegardée une fois.
Les futurs niveaux suivent la nouvelle roulette. La résurrection initialise
le compteur à zéro. Les reçus et rapports distinguent gains naturels et roulette
zombie ; une reprise ne rejoue ni gain, ni tirage, ni rapport.

La distribution est vérifiée exhaustivement : 100 tickets avant acquisition
(70/10/20) et 80 après (70/10, soit 87,5/12,5 %), plutôt que par un sondage
aléatoire. Les anciens tests d'absence de gains/tirages sont adaptés aux règles
validées, et la migration ainsi que les reprises sont testées sur disque.

## Manipulation pendant résolution : report validé

Le propriétaire a validé le report de la suppression automatique. Les protections
actuelles sont conservées ; le chantier d'attribution Linux ci-dessous reste
une amélioration future, sans sanction automatique activée dans cette livraison.

Le test `GenerationsSurvie.test_ancien_fd_ne_modifie_ni_capture_ni_publication`
et son équivalent Linux réel illustrent le contrat actuel : une écriture sur un
ancien descripteur après capture est possible, mais n'affecte pas le résultat.
Il n'existe pas de sanction automatique de suppression pour cette écriture.
La documentation publique doit distinguer cette protection du résultat d'une
attribution certaine des écritures à un joueur.

Architecture vérifiée dans `cycle_linux.py`, `survie.py` et `survie_admin.py` :

1. Contrôle des UID et confinement dans les slices cgroup v2 ; un producteur
   joueur hors confinement provoque un arrêt technique, pas une sanction.
2. Clôture des ACTIONS, attente des transactions Crypte puis gel confirmé.
   Capture cohérente des entrées et états métier dans une génération root privée.
3. Dégel ; résolution exclusivement dans `travail/`. Les anciens objets publics
   restent accessibles, y compris par des FD préalablement ouverts.
4. Second gel, installation journalisée de nouveaux inodes, protection des
   anciens dossiers, rapports puis consultation. Un FD ancien reste ancien.
5. Interruption : récupération explicite. Rollback conservateur avant résultat
   terminé/publication ; republication d'un résultat achevé sans rejouer le métier.

| Technique | Apport | Limite pour une suppression punitive |
| --- | --- | --- |
| Comparaison d'empreintes/inodes | Détecte certains écarts entre deux relevés | Ni auteur ni heure exacte ; changements restaurés invisibles, opérations moteur et reprise à distinguer. |
| inotify | Signale les changements de fichiers | Pas d'identité du processus auteur ; pertes possibles, surveillance non récursive automatique. |
| fanotify avec identité de processus | Meilleure attribution des événements couverts | Angles morts, notamment modifications par mmap, débordement de file et processus terminé ; insuffisant seul. |
| Audit noyau + collecteur privilégié | Piste pour relier acteur, opération et objet | Couverture à démontrer sur Raspberry Pi, FD anciens, mmap, renommages, changements de filesystem, règles d'audit et pertes de messages ; aucun prototype déclaré fiable ici. |
| Gel de toute la résolution | Empêche les processus joueurs confinés d'agir | Bloque leurs terminaux pendant les combats ; prévention, pas preuve d'une manipulation ni mise en œuvre de la sanction demandée. |

Sources techniques : [inotify(7)](https://man7.org/linux/man-pages/man7/inotify.7.html),
[fanotify(7)](https://man7.org/linux/man-pages/man7/fanotify.7.html),
[auditctl(8)](https://man7.org/linux/man-pages/man8/auditctl.8.html).
Les conséquences pour Mythodea ci-dessus sont une analyse de son architecture.

Une future attribution fiable devrait persister, sous protection root : identifiant
de génération et de tour, bornes de la fenêtre interdite établies sous gel,
identité officielle `(joueur, nom canonique)` et objets capturés, identité réelle
du processus auteur, nature/résultat de l'opération et preuve unique durable.
Le propriétaire du fichier seul ne prouve pas l'auteur ; un autre joueur ne doit
jamais pouvoir faire supprimer le général visé. Les mutations moteur doivent être
exclues par leur origine authentifiée, pas seulement par leur chemin ou leur heure.
Une opération commencée légalement avant clôture ne doit pas être sanctionnée
sur la seule date de sa notification tardive. Une perte d'événements, une
interruption ou une identité ambiguë doit conduire à une récupération technique,
jamais à une suppression présumée. Les preuves d'une génération abandonnée ne
doivent pas être réutilisées dans la suivante.

Après validation de ce protocole, la décision et sa preuve devront être consommées
une seule fois dans le résultat privé, avec suppression ciblée et message explicite
du type « generalN supprimé : modification pendant la résolution du tour T,
opération attribuée à son propriétaire ». Une republication ne devra ni rejouer
la sanction ni dupliquer le rapport. Aucune surveillance ou suppression non fiable
n'est ajoutée dans cette livraison. Le report est validé ; le futur choix
technique et ses preuves restent à définir.

## Journaux : inventaire et transfert proposé

| Élément | Rôle actuel |
| --- | --- |
| `python/textes/journal_du_Toonitruand/vague_0.txt` à `vague_10.txt` | Onze tutoriels débutant. |
| `python/textes/journal_du_veteran/vague_0.txt` à `vague_10.txt` | Onze variantes pour joueurs à l'aise avec Linux. |
| `plateau.preparer_journaux()` | Personnalise joueur/racine publique, crée 0..min(vague, 10), droits root:groupe joueur 750/640. |
| `plateau.preparer_accueil()` | Intègre les journaux à l'accueil. Le Courrier les présente comme passifs. |
| `survie._ouvrir_tour_survie()`, fin de `_resoudre_tour_capture()`, reprise dans `lancer_partie_survie()` | Publication initiale, nouvelle vague et rattrapage des manquants. |
| `cycle_linux.Generations` | Notification initiale avec les deux commandes `cat` ; capture/publication des documents avec le village. |
| `rapports.migrer_anciens_rapports()` | Migration ciblée de conseils 0/2 citant d'anciens chemins du Clocher ; `preparer_journaux()` remplace aussi les anciens PDF cités en vague 6. |
| Tests | `test_accueil_survie.py`, `test_notifications_survie.py`, `test_permissions_reelles.py` et tests de générations. |

Déblocage fondé sur la vague atteinte, pas la victoire : vague 0 au démarrage,
N après la résolution qui produit N, également à la défaite. Rattrapage à partir
du tour/phase, sans suivi individuel de lecture. Aucun état de succès, quête,
flag, récompense ou cooldown n'est consommé par ces textes. Ils décrivent les
combats, bâtiments, Crypte, entraînement et surnombre ; les mécanismes restent
indépendants de leur lecture. Les journaux techniques de gel, publication et
combat sont des éléments distincts, indispensables au fonctionnement/replay.

Proposition, sans implémentation : exporter les 22 contenus dans un catalogue
versionné du site, avec IDs stables (`journal.toonitruand.vague_6`, etc.), audience,
locale, ordre, version et condition actuelle `vague_atteinte >= N`. Conserver les
paramètres de chemins explicitement, sans réécrire arbitrairement les commandes.
Publier plus tard un état de progression minimal autorisé par joueur depuis une
génération achevée ; le navigateur n'est jamais l'autorité des récompenses. Si les
parties restent hors ligne, prévoir un import explicite de cet état.

Le futur service de succès pourra consommer des événements métier stables,
identifiés par partie/génération/événement, dédupliqués côté serveur. Distinguer
les droits de lecture d'un contenu des attributions de récompenses existantes.
N'exporter ni flags secrets, profils privés complets, chemins administratifs ou
journaux de récupération. Valider d'abord comptes/site, consentement de transfert,
format et conditions de succès. Aucun journal supprimé ; aucun succès développé.

## Vérifications complémentaires

| Règle | Constat et couverture |
| --- | --- |
| Recrutement home/caserne | `securite.auditer_entrainement()` conserve les anciennes unités, retire les ajouts interdits et annule le départ prématuré sans repli supplémentaire. Tests entraînement/rappel et Linux réels. |
| Homogénéité | `generaux.lire_blocs_general()` retire minoritaires ou tous les combattants et messagers lors d'une égalité majoritaire ; Bouclier vivant traité séparément. L'exception commune vise les non-combattants (Messager), pas tout type portant le mot soutien : le Chaman reste combattant. |
| Capacité | Contrôle en places, retrait arrière/gauche/droite/avant après unités invalides ; exception temporaire des créations zombies territoriales conservée. |
| Étendards | Capacité persistante après destruction du marqueur ; recréation gratuite pendant les ACTIONS suivantes. Moral avant étendard dans `soldats.pertes()`, charges par soldat conservées par le contexte territorial. Tests orientations/étendards. |
| Déploiement initial | Garnison permise dès tour 0 ; les récompenses Crypte immédiates sont enregistrées avant exposition et peuvent rejoindre le village pendant ACTIONS. Interdiction de sortie prématurée sur le front conservée. Tests cycle, Crypte scanner et permissions. |
| Retraite | Destination calculée par plus courte distance au village, pas de priorité arbitraire entre joueurs. Destination occupée par ennemi actif refusée dans le cycle ; manque de place sur front laisse le général sur place, village plein accueille en caserne. Pas de sanction de repli pour cette retraite. |
| Engagement frontal | Profil Survie : `configurations_terrain={}` ; `combats.resoudre_combat_range()` utilise `attaque_frontale=False` par défaut. L'implémentation reste disponible et testée. Le choc initial entre blocs est conservé. |
| Rapports | Sanctions principales déjà explicites ; lacunes constatées pour refus de retraite et suppression détaillée de copies, corrigées sans changer leurs décisions. |

Limites constatées hors cycle : l'API immédiate de retraite ne vérifie pas elle-même
la présence ennemie à destination ; le contrôle est assuré par l'orchestrateur
du cycle différé (et la branche d'impasse). Ne pas présenter un appel isolé comme
une validation complète du tour. Les cartes à plusieurs routes de même distance
restent explicitement refusées ; aucune nouvelle règle de départage n'est ajoutée.

## Simulateur et site

Le simulateur vérifie le catalogue complet et les SHA-256 des 28 modules. Le
verrou et le runtime local `.runtime/engine-2060ee1` sont synchronisés depuis
les blobs Git du commit `2060ee1`, sans modifications moteur locales. Le
catalogue contient `avant_garde` uniquement comme étiquette innée, ainsi que
les poids de roulette zombie ; le champ supprimé `fabrication` n'est plus exporté.

L'adaptateur appelle les API officielles pour génération, gains naturels,
roulette, capacité et combat. Les profils générés portent `zombie_places` ;
les profils historiques sans ce champ gardent leurs capacités. Le formulaire
propose les trois récompenses, retire Mort-vivant après acquisition, accepte
les gains de +1 PC et ajoute les places de roulette aux places naturelles.
Le tirage d'un niveau reconstruit les acquisitions précédentes, y compris les
places, et appelle la roulette du moteur. Les liens du simulateur utilisent
les sections existantes de l'encyclopédie.

La copie historique `.dev/simulator-work` demeure sur `645fada`. Elle n'est pas
la référence de cette livraison : les validations portent sur le dépôt maintenu
`Mythodea_web`. Ne pas utiliser son ancien verrou pour lancer ou déployer le
simulateur actuel. Son rapprochement global avec la refonte reste séparé.

L'encyclopédie issue de la refonte, présente dans ce checkout, contient déjà les
décisions Cruelle/zombie du propriétaire. Elles sont conservées. Seule sa référence obsolète au dossier
Linux `bestiaire/` est retirée de l'inventaire de l'Hôtel de Ville. Aucune fusion
ni modification de structure du site. Le Bestiaire web reste distinct du système
Linux retiré.

## Périmètre de cette reprise

- Aucun nouveau changement de gameplay : le moteur `2060ee1` est conservé.
- Moteur : retrait des assertions du champ `fabrication` supprimé, vérification
  des recettes ; mode `linux-real` du validateur pour les copies jetables.
- Web : verrou/catalogue, formulaire zombie, oracles et tests de parité,
  parcours navigateur, liens d'aide du simulateur, documentation technique,
  référence obsolète du Bestiaire Linux dans `encyclopedie.html`.
- Formulaire : quand une modification du niveau déplace une récompense de la
  période vivante à la période zombie, les anciens gains PC et étiquettes
  devenus incompatibles sont retirés ; ils ne bloquent plus la simulation.
- Tests navigateur configurables par URL et navigateur pour Linux ; serveur
  de validation avec port distinct afin de préserver tout service déjà lancé.
- Spécifications moteur et présent dossier : décisions validées, migration,
  sécurité reportée et résultats réels. Les travaux déjà commités ne sont pas rejoués.

## Validation

Les suites ont été exécutées sous Ubuntu WSL avec Python 3, systemd et cgroup v2. Les scénarios
utilisent des plateaux temporaires ; aucun `/game` réel n'est modifié. Les tests
de permissions réelles créent/nettoient leurs comptes temporaires après contrôle
de leur absence. Cette validation ne remplace pas un essai Raspberry Pi/SSH.

| Vérification | Résultat final | Trace locale (ignorée par Git) |
| --- | --- | --- |
| Compilation `py_compile` des modules Python de la copie moteur | Réussie | Exécutée par `.dev/run_linux_validation.py engine` avant la suite. |
| Suite complète moteur | 745 tests réussis, 74,594 s | `.dev/validation-engine.log` |
| Permissions isolées avec vrais UID | 7 tests réussis, 2,935 s | `.dev/validation-permissions.log` |
| Permissions/Crypte réelles, gel cgroup, reprises et Bestiaire/bibliothèque | 33 tests réussis, 28,959 s | `.dev/validation-linux-real.log` |
| Simulateur maintenu et moteur verrouillé `2060ee1`, parité et confinement Bubblewrap | 79 tests réussis, 79,383 s | `Mythodea_web/test-results/python-linux.log` |
| Parcours Chromium Linux, ordinateur/mobile | 5 parcours réussis : configuration, progression, Hybride/Étendards, modes et parcours général | `Mythodea_web/test-results/browser_*.log`, captures PNG |
| Compilation du backend/scripts/tests web, syntaxe JavaScript, 28 empreintes runtime et `git diff --check` | Réussies | Contrôles locaux sous Linux et comparaison du verrou |

Total Python : **864 tests réussis, aucun ignoré**. Les échecs intermédiaires
étaient un test de champ catalogue supprimé, des scénarios sans déblocage
Sauvageon et un test d'ancienne page d'aide ; ils ont été corrigés puis les
suites complètes ont été relancées. Les tests de probabilités exactes et de
conservation des acquis sont inclus dans la suite moteur.

Les parcours navigateur ont aussi mis au jour deux attentes périmées (couleur
du thème et ancien hash moteur codés dans les tests) et une vraie incohérence
du formulaire lors d'un changement de période vivante/zombie. Les corrections
sont vérifiées, notamment +1 PC naturel, les deux gains de roulette numériques,
le retrait de Mort-vivant une fois acquis, la capacité effective et la suppression
des anciennes récompenses devenues incompatibles. Les parcours concernés ont
été relancés après le dernier correctif. Les navigateurs et le backend tournent
sous Linux ; les API exécutent le moteur dans Bubblewrap.

Les serveurs de validation sur les ports 18080/18081 ont été arrêtés après
les tests et leurs copies jetables nettoyées. Le service préexistant sur 8080
n'a pas été redémarré : le relancer depuis les sources maintenues pour charger
le nouveau verrou lors de la prochaine utilisation. Aucun déploiement effectué.

Commandes reproductibles depuis la racine du moteur sous Linux :

```bash
python3 -B .dev/run_linux_validation.py engine
sudo python3 -B .dev/run_linux_validation.py permissions
# Exclusivement dans une VM de test : j1, j2 et mythodea_allies doivent être absents.
sudo python3 -B .dev/run_linux_validation.py linux-real
# Depuis Mythodea_web, sous utilisateur Linux non root :
python3 -B scripts/sync_engine.py --source ../Mythodea_code --commit 2060ee1
python3 -B scripts/prepare_engine.py --source ../Mythodea_code
python3 -B scripts/validate_linux.py
# Terminal de serveur navigateur, puis autre terminal pour les parcours :
python3 -B scripts/validate_linux.py --serve --port 18080
MYTHODEA_SIMULATOR_URL=http://127.0.0.1:18080/simulateur.html \
MYTHODEA_BROWSER_CHANNEL=chromium python3 -B scripts/test_browsers.py
```

La préparation refuse un runtime déjà présent : utiliser celui dont les
empreintes ont été vérifiées, ou une nouvelle destination explicite. Aucune
sanction automatique pendant résolution n'est activée, conformément au report
validé. Une validation Raspberry Pi/SSH reste à réaliser sur la cible matérielle.

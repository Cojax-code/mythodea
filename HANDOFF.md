# Mythodea V2 — Cohérence des règles

État au 2 décembre 2026. Dépôt moteur sur `v2.0`, base `16c7815`.
Site consulté sur `refonte-public-v2`, sans modification ni fusion.
Les modifications de cette session ne sont pas commitées.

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

## Décisions demandées, non encore validées

Les questions ont été présentées dans la conversation. Tant que les réponses
ne sont pas reçues, conserver les comportements actuels ci-dessous. La demande
initiale exige expressément une validation avant ces changements d'équilibrage.

### Cruelle

État vérifié : `combats.malus_cruelle()` applique l'effet appris actif sans
compter d'unités. Le malus personnel est figé pour un duel entre généraux par
`effets_moral_duel()` ; le QG conserve un instantané territorial préparé par
`commandement.instantane_qg_territorial()`. La formule demeure
`PC × 1/2 × rang` points de pourcentage retirés au moral utilisé pour les
sauvetages, avec fractions exactes et plancher zéro. Le QG combattant ne reçoit
pas une seconde application de son malus global.

Choix possibles à valider :

| Paramètre | Possibilités et conséquences |
| --- | --- |
| Seuil | 5 proposé ; effet intégral dès 5, aucun supplément au-delà. |
| Comptage personnel | Toute l'armée du général : plusieurs blocs contribuent. Bloc engagé : effet plus local, déplacement du calcul au niveau des confrontations de blocs. |
| Moment | Début de bataille : stable malgré les pertes. Avant chaque duel de généraux : se désactive au duel suivant sous le seuil. Avant chaque confrontation de blocs : réaction plus rapide, changement plus important de la portée actuelle. |
| QG | Compter son armée propre ; ou exiger le seuil chez chaque bénéficiaire ; ou compter tout le camp engagé. Ces choix n'ont pas la même puissance et ne sont pas interchangeables. Avec un seuil par bloc, il faut désigner explicitement le bloc pertinent du QG hors duel. |
| Pertes | Seuil figé pour le territoire ; ou nouvelle vérification sur les survivants, sans changer les PC/rangs figés du QG. Destruction et retraite acceptée du QG retirent toujours ses effets globaux. |

Recommandation proposée : 5 unités innées cruelles dans l'armée de chaque
émetteur, y compris celle du QG pour son effet global ; contrôle avant chaque
duel, identique pour les deux adversaires avant les pertes simultanées. Les
Sauvageons, Orcs assaillants, Orcs archers et Chamans portent cette étiquette.
Cette recommandation n'est pas implémentée. Prévoir tests 4/5/6 unités, types
répartis entre blocs, pertes sous le seuil, PC nuls, sélection inactive, QG avec
Messager, renforts, destruction/retraite et absence de double application.

### PC du général zombifié

État vérifié : `progression.monter_niveau()` gagne deux places par niveau
postérieur à la zombification ; seul tirage existant, 20 % pour apprendre
`mort_vivant` au rang 1 tant que l'étiquette est inconnue. Pas de roulette,
gains naturels, palier supplémentaire, QG ou nouvel étendard ; moral neutralisé.

Propositions : +1 PC avec 5 %, 10 % ou 15 % de probabilité par niveau zombie
(espérance respective : 0,05 / 0,10 / 0,15 PC par niveau). Recommandation :
10 %, indépendante du tirage Mort-vivant ; les deux gains peuvent coïncider.
Un tirage exclusif empêcherait cette coïncidence et modifierait leur relation :
ne pas l'introduire implicitement. Aucun de ces changements n'est appliqué.
L'implémentation future devra enregistrer les deux gains dans le reçu privé et
le rapport personnel sans casser le retour historique de `monter_niveau()`.
Tester notamment acquisition simultanée, absence de gain, étiquette déjà connue,
reprise sans nouveau tirage et conservation de l'emplacement spécial.

## Manipulation pendant résolution : constat et propositions

Le test `GenerationsSurvie.test_ancien_fd_ne_modifie_ni_capture_ni_publication`
et son équivalent Linux réel illustrent le contrat actuel : une écriture sur un
ancien descripteur après capture est possible, mais n'affecte pas le résultat.
Il n'existe pas de sanction automatique de suppression pour cette écriture.
La phrase correspondante de `Mythodea_web/regles.html` dépasse donc la protection
réellement implémentée.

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
n'est ajoutée dans cette livraison. Le choix technique reste à valider.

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

Le simulateur vérifie le catalogue complet et les SHA-256, pas seulement les
signatures des fonctions. Son verrou actuel référence `cb4da67` ; remplacer
seulement les sources échoue volontairement avec « Catalogue incompatible ».
Le validateur `.dev/run_linux_validation.py web-current` réexporte maintenant le
catalogue avec l'exporteur officiel du site, dans sa seule copie temporaire.

Après commit moteur validé, adapter Mythodea-web avec
`scripts/sync_engine.py --source <dépôt moteur> --commit <commit validé>`, puis
préparer la révision par `scripts/prepare_engine.py` et relancer ses tests.
Cela actualisera `unit_details`, les empreintes et la révision ; `avant_garde`
doit rester absent de la liste des étiquettes apprenables. Aucun changement de
calcul dans l'adaptateur n'est nécessaire pour ce bonus inné.

La copie `.dev/simulator-work` conserve un verrou plus ancien (`645fada`),
différent du site maintenu (`cb4da67`). Elle n'a pas été utilisée comme référence
de parité ni synchronisée silencieusement ; les 74 tests ci-dessous portent
sur une copie du dépôt Mythodea-web actuellement ouvert.

Une fois Cruelle/PC zombies décidés et implémentés, synchroniser de nouveau le
moteur et les explications de l'encyclopédie. La règle publique de suppression
pendant résolution doit être présentée comme en attente tant que la preuve
technique n'est pas établie. Ne pas confondre le Bestiaire web, conservé, avec
le système Linux retiré. Aucun fichier de Mythodea-web modifié ici.

## Fichiers modifiés

- Moteur : `python/catalogues.py`, `combats.py`, `defis.py`, `mouvements.py`,
  `securite.py`, `survie.py`.
- Tests : `.dev/tests/test_unites_v2.py`, `test_defis_survie.py`,
  `test_cycle_survie.py`, `test_activites_survie.py`,
  `python/tests_linux/test_permissions_reelles.py` ;
  `.dev/run_linux_validation.py` pour l'export du catalogue de test.
- Exemple retiré : `.dev/exemples/bestiaire_cavalerie_lourde.txt`.
- Documentation : `.docs/REGLES_V2.md`, `.docs/MYTHODEA_SPEC.md`,
  `.docs/SURVIE_SPEC.md`, `.docs/TESTS_LINUX_SURVIE.md`, ce `HANDOFF.md`.

## Validation

Les suites ont été exécutées sous Ubuntu WSL avec Python 3, systemd et cgroup v2. Les scénarios
utilisent des plateaux temporaires ; aucun `/game` réel n'est modifié. Les tests
de permissions réelles créent/nettoient leurs comptes temporaires après contrôle
de leur absence. Cette validation ne remplace pas un essai Raspberry Pi/SSH.

| Vérification | Résultat final | Trace locale (ignorée par Git) |
| --- | --- | --- |
| Compilation `py_compile` des modules Python de la copie moteur | Réussie | Exécutée par `.dev/run_linux_validation.py engine` avant la suite. |
| Suite complète moteur | 739 tests, tous réussis, 78,5 s | `.dev/validation-engine.log` |
| Permissions isolées avec vrais UID | 7 tests, tous réussis | `.dev/validation-permissions.log` |
| Permissions/Crypte réelles, gel cgroup et reprises | 32 tests, tous réussis, 43,9 s | `.dev/validation-linux-reelle.log` |
| Nouveau test Linux Bestiaire/bibliothèque | 1 test réussi | `.dev/validation-bestiaire-linux.log` |
| Simulateur maintenu, nouveau moteur et catalogue réexporté dans une copie temporaire | 74 tests, tous réussis, 73,6 s | `.dev/validation-web-current.log` |

Total final : 853 tests réussis, aucun ignoré dans ces exécutions. Le premier
essai du simulateur a échoué au contrôle du catalogue périmé ; le validateur a
été corrigé pour réexporter celui-ci avant la suite finale. Le verrou du site
maintenu reste inchangé. Une première suite moteur de 738 tests avait également
réussi avant l'ajout des dernières vérifications de rapports.

Commandes reproductibles depuis la racine du moteur sous Linux :

```bash
python3 -B .dev/run_linux_validation.py engine
sudo python3 -B .dev/run_linux_validation.py permissions
# Exclusivement dans une VM de test : j1, j2 et mythodea_allies doivent être absents.
sudo python3 -B -m unittest discover -s python/tests_linux -p '*reelle*.py' -v
python3 -B .dev/run_linux_validation.py web-current
```

La suite réelle complète contient désormais le test Bestiaire supplémentaire,
soit 33 tests ; lors de cette session il a été lancé séparément après les 32
tests existants. Aucun nouveau tirage d'équilibrage ni sanction pendant
résolution n'a été validé par ces tests, puisque ces comportements sont en attente.

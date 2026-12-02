"""Tests destructifs UNIQUEMENT pour leurs comptes temporaires j1/j2.

Exiger une VM Linux dédiée où j1, j2 et mythodea_allies n'existent pas.
Ne touche jamais /game ni /home/j1 ou /home/j2. Aucun droit Unix simulé.
"""
import grp
import json
import os
from pathlib import Path
import pwd
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
import cycle_linux
import etat
import generaux
import plateau
import rapports
import securite
import survie
import survie_admin


@unittest.skipUnless(sys.platform == 'linux' and os.geteuid() == 0, 'Linux réel, root et systemd requis')
class PermissionsReelles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for nom in ('j1', 'j2'):
            try:
                pwd.getpwnam(nom)
            except KeyError:
                pass
            else:
                raise RuntimeError('Environnement non isolé : compte existant ' + nom)
        try:
            grp.getgrnam('mythodea_allies')
        except KeyError:
            pass
        else:
            raise RuntimeError('Le groupe mythodea_allies existe déjà : utiliser une VM dédiée.')
        cls.crees = []
        cls.addClassCleanup(cls.nettoyer_comptes)
        subprocess.run(['groupadd', 'mythodea_allies'], check=True)
        cls.groupe_cree = True
        for nom in ('j1', 'j2'):
            subprocess.run(['useradd', '--no-create-home', '--user-group', '--home-dir', '/nonexistent',
                            '--shell', '/usr/sbin/nologin', '--groups', 'mythodea_allies', nom], check=True)
            cls.crees.append(nom)

    @classmethod
    def nettoyer_comptes(cls):
        for nom in reversed(cls.crees):
            uid = pwd.getpwnam(nom).pw_uid
            subprocess.run(['systemctl', 'stop', f'user@{uid}.service'], check=False)
            subprocess.run(['systemctl', 'stop', f'user-{uid}.slice'], check=False)
            subprocess.run(['userdel', nom], check=True)
        if getattr(cls, 'groupe_cree', False):
            subprocess.run(['groupdel', 'mythodea_allies'], check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='mythodea-linux-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.root.chmod(0o755)
        config.game_path = self.root / 'game'
        config.game_path.mkdir(mode=0o755)
        for nom, relatif in {'positions_generaux_path': '.systeme/positions_generaux.txt',
            'fatigue_generaux_path': '.systeme/fatigue_generaux.txt',
            'controle_territoires_path': '.systeme/controle_territoires.txt', 'repli_path': 'repli',
            'meteo_path': '.systeme/meteo.txt', 'rapport_dir': 'rapport',
            'rapport_long_path': '.systeme/archives.log', 'rapport_court_path': 'rapport/rapport_court.txt',
            'rapports_territoires_dir': 'rapport/territoires'}.items():
            setattr(config, nom, config.game_path / relatif)
        self.c = config.configuration_mode('survie')
        self.c.update(duree_gel_secondes=0, duree_phase_action_secondes=0,
                      duree_consultation_secondes=0, publication_homes_path=self.root / 'staging')
        self.c['homes'] = {j: self.root / 'homes' / j for j in ('j1', 'j2')}
        for j, home in self.c['homes'].items():
            home.mkdir(parents=True)
            compte = pwd.getpwnam(j)
            os.chown(home, compte.pw_uid, compte.pw_gid)
            home.chmod(0o700)
        self.g = cycle_linux.Generations(self.c)
        self.g.preparer()
        survie.ouvrir_tour_survie(self.c)
        # Fichier neutre du scénario : la V2 ne crée plus ordre.txt.
        for joueur, home in self.c['homes'].items():
            (home / 'general1/info/notes_test.txt').write_text('1-2\n')
            generaux.donner_permissions_general(home / 'general1', joueur)
        self.general = self.c['homes']['j1'] / 'general1'
        (self.general / 'avant/infanterie1').mkdir()
        (self.general / 'avant/infanterie1/arc').touch()
        generaux.donner_permissions_general(self.general, 'j1')

    def en_joueur(self, joueur, code, *args):
        return subprocess.run(['runuser', '-u', joueur, '--', sys.executable, '-c', code, *map(str, args)],
                              text=True, capture_output=True)

    def test_actions_ecriture_uid_gid_et_separation_joueurs_bot(self):
        for j in ('j1', 'j2'):
            home = self.c['homes'][j]
            self.assertEqual(home.stat().st_uid, pwd.getpwnam(j).pw_uid)
            self.assertEqual(self.en_joueur(j, "from pathlib import Path; import sys; Path(sys.argv[1]).write_text('1-2')",
                                           home / 'general1/info/notes_test.txt').returncode, 0)
        interdit = self.en_joueur('j1', "from pathlib import Path; import sys; Path(sys.argv[1]).read_text()",
                                 self.c['homes']['j2'] / 'general1/info/notes_test.txt')
        self.assertNotEqual(interdit.returncode, 0)
        for territoire in self.c['territoires']:
            p = territoire / 'bot'
            self.assertEqual(p.stat().st_mode & 0o777, 0o700)
            self.assertNotEqual(self.en_joueur('j1', 'import os,sys; os.listdir(sys.argv[1])', p).returncode, 0)
        for p in (self.c['game_path'] / 'village/j1/garnison',
                  self.c['game_path'] / 'village/j1/caserne_militaire',
                  self.c['game_path'] / 'est_1/j1/renforts/5', self.c['repli_path'] / 'j1'):
            self.assertEqual(p.stat().st_mode & 0o777, 0o700)

    def test_etats_moteur_prives_y_compris_compteurs(self):
        systeme = self.c['game_path'] / '.systeme'
        self.assertEqual((systeme.stat().st_uid, systeme.stat().st_gid, systeme.stat().st_mode & 0o777),
                         (0, grp.getgrnam('mythodea_allies').gr_gid, 0o710))
        for j in ('j1', 'j2'):
            liste = subprocess.run(['runuser', '-u', j, '--', 'ls', str(systeme)],
                                   capture_output=True)
            self.assertNotEqual(liste.returncode, 0)
        for p in (self.c['game_path'] / '.systeme').iterdir():
            if p.is_file():
                self.assertEqual((p.stat().st_uid, p.stat().st_gid, p.stat().st_mode & 0o777), (0, 0, 0o600))
                for j in ('j1', 'j2'):
                    self.assertNotEqual(self.en_joueur(j, 'import sys; open(sys.argv[1]).read()', p).returncode, 0)
                    self.assertNotEqual(self.en_joueur(j, "import sys; open(sys.argv[1],'a').write('x')", p).returncode, 0)
            elif p.is_dir():
                self.assertEqual((p.stat().st_uid, p.stat().st_gid, p.stat().st_mode & 0o777), (0, 0, 0o700))
                for j in ('j1', 'j2'):
                    self.assertNotEqual(self.en_joueur(j, 'import os,sys; os.chdir(sys.argv[1])', p).returncode, 0)

    def test_renforcement_garnison_refuse_meme_apres_chmod_joueur(self):
        # Installer un état de départ du scénario, puis relever sa référence
        # sous gel comme lors d'une publication. Le joueur tente ensuite l'ajout.
        destination = self.c['game_path'] / 'village/j1/garnison/1/general1'
        self.general.rename(destination)
        positions = etat.charger_positions_generaux()
        positions['j1:general1'] = 'village'
        etat.sauvegarder_positions_generaux(positions)
        self.g.backend.geler()
        try:
            self.g.backend.verifier_gel()
            securite.memoriser_unites_actions(self.c, 0)
        finally:
            self.g.backend.degeler()
        tentative = self.en_joueur('j1',
            'import pathlib,sys; p=pathlib.Path(sys.argv[1]); p.chmod(0o700); '
            '(p/"infanterie2").mkdir(); (p/"infanterie2/arc").touch()', destination / 'avant')
        self.assertEqual(tentative.returncode, 0, tentative.stderr)
        survie.resoudre_tour_survie(self.c, gestion=self.g)
        self.assertTrue((destination / 'avant/infanterie1/arc').exists())
        self.assertFalse((destination / 'avant/infanterie2').exists())
        reference = self.c['game_path'] / '.systeme/unites_actions.json'
        self.assertEqual((reference.stat().st_uid, reference.stat().st_gid,
                          reference.stat().st_mode & 0o777), (0, 0, 0o600))

    def test_arborescence_accueil_et_renforts_exterieurs(self):
        self.g.afficher(0, 'actions', 0)
        game = self.c['game_path']
        for ancien in ('systeme', 'clocher', 'communication'):
            self.assertFalse((game / ancien).exists())
        for j in ('j1', 'j2'):
            for nom in ('etat_tour.log',):
                p = game / 'village/clocher' / nom
                self.assertEqual(self.en_joueur(j, 'import sys; open(sys.argv[1]).read()', p).returncode, 0)
            village = game / 'village' / j
            for ancien in ('poste', 'clocher', 'renforts'):
                self.assertFalse((village / ancien).exists())
            for nom in ('hotel_de_ville', 'hotel_de_ville/courrier',
                        'hotel_de_ville/journal_du_Toonitruand', 'hotel_de_ville/journal_du_veteran'):
                self.assertEqual(self.en_joueur(j, 'import os,sys; os.listdir(sys.argv[1])', village / nom).returncode, 0)
            for territoire in self.c['territoires']:
                if territoire.name != 'village':
                    for numero in range(5, 21):
                        p = territoire / j / 'renforts' / str(numero)
                        self.assertEqual(self.en_joueur(j, 'import os,sys; os.chdir(sys.argv[1])', p).returncode, 0)

    def test_accueil_lecture_ecriture_et_separation_des_joueurs(self):
        hotel = self.c['game_path'] / 'village/j1/hotel_de_ville'
        lire = 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text())'
        ecrire = "import sys; open(sys.argv[1], 'a').write('demande')"
        for nom in ('rapport.txt', 'journal_du_Toonitruand/vague_0.txt',
                    'rapport_exploration.txt',
                    'journal_du_veteran/vague_0.txt',
                    'courrier/reception_message.txt', 'courrier/liste_requetes.txt'):
            self.assertEqual(self.en_joueur('j1', lire, hotel / nom).returncode, 0)
            self.assertNotEqual(self.en_joueur('j1', ecrire, hotel / nom).returncode, 0)
            self.assertNotEqual(self.en_joueur('j2', lire, hotel / nom).returncode, 0)
        envoi = hotel / 'courrier/envoie_message.txt'
        self.assertEqual(self.en_joueur('j1', ecrire, envoi).returncode, 0)
        self.g.permissions_consultation()
        self.assertNotEqual(self.en_joueur('j1', ecrire, envoi).returncode, 0)
        self.g.permissions_actions()
        self.assertEqual(self.en_joueur('j1', ecrire, envoi).returncode, 0)
        self.assertEqual(self.en_joueur('j1', lire, hotel / 'rapport.txt').returncode, 0)
        self.assertNotEqual(self.en_joueur('j1', ecrire, hotel / 'rapport.txt').returncode, 0)
        self.assertFalse((self.c['game_path'] / 'village/j1/renforts').exists())

    def test_retrait_bestiaire_preserve_livres_et_refuse_objet_joueur(self):
        import crypte
        import defis
        hotel = self.c['game_path'] / 'village/j1/hotel_de_ville'
        crypte.preparer_bibliotheque(self.c)
        livres = {p: (p.read_bytes(), p.stat().st_mode, p.stat().st_uid, p.stat().st_gid)
                  for p in (hotel / 'bibliotheque').iterdir()}
        ancien = hotel / 'bestiaire'
        ancien.mkdir(mode=0o750)
        fiche = ancien / 'cavalerie_lourde.txt'
        fiche.write_text('Ancienne fiche')
        os.chown(fiche, pwd.getpwnam('j1').pw_uid, pwd.getpwnam('j1').pw_gid)
        with self.assertRaisesRegex(RuntimeError, 'non sûre'):
            defis.retirer_ancien_bestiaire(self.c, 'j1')
        self.assertTrue(fiche.exists())
        os.chown(fiche, 0, pwd.getpwnam('j1').pw_gid)
        fiche.chmod(0o640)
        defis.retirer_ancien_bestiaire(self.c, 'j1')
        defis.retirer_ancien_bestiaire(self.c, 'j1')
        self.assertFalse(ancien.exists())
        for p, attendu in livres.items():
            self.assertEqual((p.read_bytes(), p.stat().st_mode, p.stat().st_uid, p.stat().st_gid), attendu)
            self.assertEqual(self.en_joueur('j1', 'import sys; open(sys.argv[1]).read()', p).returncode, 0)
            self.assertNotEqual(self.en_joueur('j2', 'import sys; open(sys.argv[1]).read()', p).returncode, 0)

    def test_exploration_permissions_reelles_actions_consultation_et_publication(self):
        lire = 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text())'
        ecrire = "import sys; open(sys.argv[1], 'a').write('faux bilan')"
        for etape in ('initial', 'publication', 'actions'):
            if etape == 'publication':
                survie.resoudre_tour_survie(self.c, gestion=self.g)
            elif etape == 'actions':
                self.g.permissions_actions()
            for joueur, autre in (('j1', 'j2'), ('j2', 'j1')):
                p = self.c['game_path'] / 'village' / joueur / 'hotel_de_ville/rapport_exploration.txt'
                self.assertEqual((p.stat().st_uid, p.stat().st_gid), (0, grp.getgrnam(joueur).gr_gid))
                self.assertEqual(p.stat().st_mode & 0o777, 0o440 if etape == 'publication' else 0o640)
                self.assertEqual(self.en_joueur(joueur, lire, p).returncode, 0)
                self.assertNotEqual(self.en_joueur(joueur, ecrire, p).returncode, 0)
                self.assertNotEqual(self.en_joueur(autre, lire, p).returncode, 0)

    def test_capture_reelle_uid_preserve_root_peut_modifier_joueur_non(self):
        prive, _ = self.g.capturer(0)
        p = prive['game_path'].parent / 'homes/j1/general1/info/notes_test.txt'
        self.assertEqual(p.stat().st_uid, pwd.getpwnam('j1').pw_uid)
        self.assertNotEqual(self.en_joueur('j1', "import sys; open(sys.argv[1],'w').write('x')", p).returncode, 0)
        p.write_text('root travaille')
        self.assertEqual(p.read_text(), 'root travaille')

    def test_selection_joueur_capture_et_publication_permissions_reelles(self):
        import progression
        choix = self.general / 'info/etiquettes_actives.txt'
        code = ("from pathlib import Path; import sys; p=Path(sys.argv[1]); "
                "p.write_text(''); p.chmod(0o600)")
        self.assertEqual(self.en_joueur('j1', code, choix).returncode, 0)
        self.assertNotEqual(self.en_joueur('j2', code, choix).returncode, 0)
        profil_avant = progression.charger()['j1:general1']
        survie.resoudre_tour_survie(self.c, gestion=self.g)
        self.assertEqual(progression.charger()['j1:general1'], profil_avant)
        self.assertEqual(choix.read_text(), '')
        self.assertEqual(choix.stat().st_uid, pwd.getpwnam('j1').pw_uid)
        self.assertEqual(choix.stat().st_mode & 0o777, 0o400)
        self.assertNotEqual(self.en_joueur('j1', code, choix).returncode, 0)
        self.g.permissions_actions()
        self.assertEqual(choix.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.en_joueur('j1', code, choix).returncode, 0)

    def test_selection_liee_ou_speciale_refusee_avant_capture(self):
        choix = self.general / 'info/etiquettes_actives.txt'
        source = self.general / 'info/notes_test.txt'
        for genre in ('physique', 'symbolique', 'fifo', 'dossier'):
            with self.subTest(genre=genre):
                if genre == 'physique':
                    os.link(source, choix)
                elif genre == 'symbolique':
                    choix.symlink_to(source)
                elif genre == 'fifo':
                    os.mkfifo(choix)
                else:
                    choix.mkdir()
                try:
                    with self.assertRaises(RuntimeError):
                        self.g.capturer(0)
                    self.assertFalse(self.g.backend.geles)
                    self.assertEqual(source.read_text(), '1-2\n')
                finally:
                    if genre == 'dossier':
                        choix.rmdir()
                    else:
                        choix.unlink()

    def test_fd_ouvert_avant_capture_independant_apres_publication(self):
        ordre = self.general / 'info/notes_test.txt'
        with ordre.open('r+b') as fd:
            original = survie._resoudre_tour_capture
            def tardif(c, aleatoire):
                fd.write(b'3-1\n')
                fd.flush()
                return original(c, aleatoire)
            with patch.object(survie, '_resoudre_tour_capture', side_effect=tardif):
                survie.resoudre_tour_survie(self.c, gestion=self.g)
            fd.seek(0)
            fd.write(b'2-2\n')
            fd.flush()
            self.assertEqual(ordre.read_text(), '1-2\n')
        self.assertEqual(self.c['homes']['j1'].stat().st_uid, pwd.getpwnam('j1').pw_uid)

    def test_consultation_lecture_et_retour_droits_actions(self):
        survie.resoudre_tour_survie(self.c, gestion=self.g)
        p = self.general / 'info/notes_test.txt'
        self.assertNotEqual(self.en_joueur('j1', "import sys; open(sys.argv[1],'w').write('x')", p).returncode, 0)
        self.assertEqual(self.en_joueur('j1', 'import sys; print(open(sys.argv[1]).read())', p).returncode, 0)
        self.g.permissions_actions()
        self.assertEqual(self.en_joueur('j1', "import sys; open(sys.argv[1],'w').write('1-2')", p).returncode, 0)

    def test_rapports_allies_et_journal_technique(self):
        with rapports.droits_allies(self.g.gid):
            rapports.preparer_rapports(self.c)
        for p in (config.rapport_court_path, config.rapport_long_path):
            self.assertEqual(p.stat().st_uid, 0)
        self.assertEqual(config.rapport_court_path.stat().st_mode & 0o777, 0o640)
        self.assertEqual(config.rapport_long_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.en_joueur('j1', 'import sys; open(sys.argv[1]).read()', config.rapport_court_path).returncode, 0)
        self.assertNotEqual(self.en_joueur('j1', 'import sys; open(sys.argv[1]).read()', config.rapport_long_path).returncode, 0)

    def test_interruption_et_verrou(self):
        with etat.verrou_cycle_survie(self.c):
            with self.assertRaises(RuntimeError):
                survie.resoudre_tour_survie(self.c, gestion=self.g)
            self.assertEqual((self.c['game_path'] / '.systeme/verrou_cycle_survie').stat().st_mode & 0o777, 0o600)
        with patch.object(survie, 'creer_vague_est', side_effect=RuntimeError('panne injectée')):
            with self.assertRaises(RuntimeError):
                survie.resoudre_tour_survie(self.c, gestion=self.g)
        self.assertEqual(etat.charger_cycle_survie(self.c)['phase'], 'recuperation')
        self.assertFalse(self.g.backend.geles)

    def test_gel_noyau_reel_processus_joueur_reprend_sans_etre_tue(self):
        compte = pwd.getpwnam('j1')
        groupe = self.g.backend.groupes[0] / 'mythodea-test'
        groupe.mkdir(exist_ok=True)
        commandes_r, commandes_w = os.pipe()
        reponses_r, reponses_w = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(commandes_w)
            os.close(reponses_r)
            os.read(commandes_r, 1)  # root attend son placement dans le cgroup
            os.setgroups([])
            os.setgid(compte.pw_gid)
            os.setuid(compte.pw_uid)
            with (self.general / 'info/notes_test.txt').open('a') as f:
                os.write(reponses_w, b'R')
                while os.read(commandes_r, 1) == b'W':
                    f.write('x')
                    f.flush()
                    os.write(reponses_w, b'O')
            os._exit(0)
        os.close(commandes_r)
        os.close(reponses_w)
        try:
            (groupe / 'cgroup.procs').write_text(str(pid))
            os.write(commandes_w, b'S')
            self.assertEqual(os.read(reponses_r, 1), b'R')
            self.g.backend.geler()
            os.write(commandes_w, b'W')
            self.assertFalse(select.select([reponses_r], [], [], 0.05)[0])
            self.g.backend.verifier_gel()
            self.g.backend.degeler()
            self.assertTrue(select.select([reponses_r], [], [], 2)[0])
            self.assertEqual(os.read(reponses_r, 1), b'O')
        finally:
            self.g.backend.degeler()
            os.write(commandes_w, b'Q')
            os.close(commandes_w)
            os.close(reponses_r)
            os.waitpid(pid, 0)
            groupe.rmdir()

    def test_arret_brutal_degel_administratif_sans_rejeu_ni_suppression_verrou(self):
        import survie_admin
        pid = os.fork()
        if pid == 0:
            self.g.marquer(0, 'capture')
            self.g.backend.geler()
            os._exit(0)  # simule l'absence totale de finally après un arrêt brutal
        _, statut = os.waitpid(pid, 0)
        self.assertEqual(statut, 0)
        verrou = self.c['game_path'] / '.systeme/verrou_cycle_survie'
        etat.ecrire_prive(verrou, str(pid))
        try:
            self.assertTrue(all('frozen 1' in (p / 'cgroup.events').read_text() for p in self.g.backend.groupes))
            with self.assertRaises(RuntimeError):
                self.g.preparer()
            survie_admin.degeler(self.c)
            self.assertTrue(verrou.exists())
            self.assertEqual(etat.charger_cycle_survie(self.c)['phase'], 'recuperation')
            self.assertTrue(all((p / 'cgroup.freeze').read_text().strip() == '0' for p in self.g.backend.groupes))
            survie_admin.retirer_verrou(self.c)
            self.assertFalse(verrou.exists())
        finally:
            for groupe in self.g.backend.groupes:
                (groupe / 'cgroup.freeze').write_text('0')

    def test_liens_refuses_et_hardlink_source_copie_independamment(self):
        source = self.general / 'info/notes_test.txt'
        lien = self.general / 'lien'
        lien.symlink_to(source)
        try:
            with self.assertRaisesRegex(RuntimeError, 'Lien interdit'):
                self.g.capturer(0)
        finally:
            lien.unlink()
        os.link(source, lien)
        with self.assertRaisesRegex(RuntimeError, 'Information liée'):
            self.g.capturer(0)
        lien.unlink()
        # Hors des informations sensibles, la copie physique reste indépendante.
        source = self.general / 'avant/infanterie1/arc'
        lien = self.general / 'avant/lien'
        os.link(source, lien)
        prive, _ = self.g.capturer(0)
        copie = prive['game_path'].parent / 'homes/j1/general1/avant/lien'
        self.assertNotEqual(copie.stat().st_ino, source.stat().st_ino)
        self.assertEqual(copie.stat().st_nlink, 1)

    def test_rollback_capture_reelle_conserve_actions_et_etats(self):
        avant = {n: (config.game_path / '.systeme' / n).read_bytes()
                 for n in config.ETATS_METIER if (config.game_path / '.systeme' / n).exists()}
        with patch.object(cycle_linux, 'copier', side_effect=OSError('capture interrompue')):
            with self.assertRaises(OSError):
                survie.resoudre_tour_survie(self.c, gestion=self.g)
        apres_capture = {n: (config.game_path / '.systeme' / n).read_bytes()
                         for n in config.ETATS_METIER if (config.game_path / '.systeme' / n).exists()}
        generation = self.g.generation
        survie_admin.rollback(self.c, gestion=self.g)
        self.assertEqual(etat.charger_cycle_survie(self.c)['phase'], 'actions')
        self.assertEqual({n: (config.game_path / '.systeme' / n).read_bytes() for n in apres_capture}, apres_capture)
        self.assertEqual((self.general / 'info/notes_test.txt').read_text(), '1-2\n')
        self.assertTrue(list(generation.glob('recuperation-*/prete.json')))
        self.assertEqual(avant['compteur_general_j1.txt'], apres_capture['compteur_general_j1.txt'])

    def test_clocher_inode_deja_lisible_avant_publication_et_consultation(self):
        remplacer = Path.replace
        gid = grp.getgrnam('mythodea_allies').gr_gid
        def verifier(source, destination):
            if destination.name == 'etat_tour.log':
                infos = source.stat()
                self.assertEqual((infos.st_uid, infos.st_gid, infos.st_mode & 0o777), (0, gid, 0o640))
            return remplacer(source, destination)
        log = config.game_path / 'village/clocher/etat_tour.log'
        with patch.object(Path, 'replace', verifier):
            for phase in ('actions', 'resolution', 'consultation'):
                self.g.afficher(0, phase)
                for joueur in ('j1', 'j2'):
                    lecture = self.en_joueur(joueur, 'from pathlib import Path; import sys; print(Path(sys.argv[1]).read_text())', log)
                    self.assertEqual(lecture.returncode, 0, lecture.stderr)
                    self.assertIn(phase.upper(), lecture.stdout)

    def test_ancien_cwd_interdit_ecriture_et_liens_personnels_preserves(self):
        ancien = self.root / 'ancien'
        ancien.mkdir()
        compte = pwd.getpwnam('j1')
        os.chown(ancien, compte.pw_uid, compte.pw_gid)
        personnel = self.root / 'personnel.txt'
        personnel.write_text('conserver')
        os.chown(personnel, compte.pw_uid, compte.pw_gid)
        personnel.chmod(0o600)
        os.link(personnel, ancien / 'lien_physique')
        (ancien / 'lien_symbolique').symlink_to(personnel)
        fd = os.open(ancien, os.O_RDONLY | os.O_DIRECTORY)
        try:
            cycle_linux.proteger_ancien(ancien)
            code = ('import os; os.fchdir(int(__import__("sys").argv[1])); '
                    f'os.setgroups([]); os.setgid({compte.pw_gid}); os.setuid({compte.pw_uid}); '
                    'open("nouveau", "w").write("interdit")')
            essai = subprocess.run([sys.executable, '-c', code, str(fd)], pass_fds=(fd,), capture_output=True)
            self.assertNotEqual(essai.returncode, 0)
            self.assertFalse((ancien / 'nouveau').exists())
        finally:
            os.close(fd)
        self.assertEqual((personnel.stat().st_uid, personnel.stat().st_mode & 0o777), (compte.pw_uid, 0o600))
        self.assertEqual(personnel.read_text(), 'conserver')

    def test_processus_joueur_hors_slice_refuse_avant_capture(self):
        compte = pwd.getpwnam('j1')
        pret_r, pret_w = os.pipe()
        fin_r, fin_w = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(pret_r)
            os.close(fin_w)
            os.setgroups([])
            os.setgid(compte.pw_gid)
            os.setuid(compte.pw_uid)
            os.write(pret_w, b'R')
            os.read(fin_r, 1)
            os._exit(0)
        os.close(pret_w)
        os.close(fin_r)
        try:
            self.assertEqual(os.read(pret_r, 1), b'R')
            with self.assertRaisesRegex(RuntimeError, 'hors confinement'):
                self.g.backend.geler()
            self.assertFalse(self.g.backend.geles)
        finally:
            os.write(fin_w, b'Q')
            os.close(fin_w)
            os.close(pret_r)
            os.waitpid(pid, 0)

    def test_republication_explicite_apres_interruption_sans_rejouer_metier(self):
        import survie_admin
        original = cycle_linux.ecrire_json
        def panne(chemin, valeur):
            if chemin.name == 'publication.json' and any(o['etat'] == 'ancien_retire' for o in valeur['operations']):
                raise RuntimeError('panne publication')
            return original(chemin, valeur)
        with patch.object(cycle_linux, 'ecrire_json', side_effect=panne):
            with self.assertRaisesRegex(RuntimeError, 'panne publication'):
                survie.resoudre_tour_survie(self.c, gestion=self.g)
        self.assertEqual(etat.charger_cycle_survie(self.c)['phase'], 'recuperation')
        with patch.object(survie, '_resoudre_tour_capture', side_effect=AssertionError('rejeu interdit')):
            survie_admin.republier(self.c, self.g.generation.name)
        self.assertEqual(etat.charger_cycle_survie(self.c)['phase'], 'consultation')
        self.assertTrue(list(self.g.generation.glob('publication.json.interrompu-*')))


if __name__ == '__main__':
    unittest.main(verbosity=2)

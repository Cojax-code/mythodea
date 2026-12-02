"""Décisions validées : seuil Cruelle et progression zombie sans perte historique."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import json
import shutil
import unittest
from unittest.mock import Mock, patch

import test_stabilisation_finale as support


class CoherenceRegles(unittest.TestCase):
    setUp = support.IntegrationFinale.setUp
    activer = support.IntegrationFinale.activer
    general = support.IntegrationFinale.general
    creer = support.IntegrationFinale.creer
    infos = support.IntegrationFinale.infos
    modules = support.IntegrationFinale.modules
    speciale = support.IntegrationFinale.speciale
    combattant = support.IntegrationFinale.combattant
    contexte = support.IntegrationFinale.contexte

    def malus(self, cible, adversaire):
        with self.combats.effets_moral_duel(cible, adversaire):
            return self.combats._MALUS_MORAL_DUEL.get()[(cible['joueur'], cible['nom'])]

    def test_cruelle_seuil_tous_blocs_exact_binaire_et_pc_rang(self):
        g = self.combattant(nombre=0, pc=15, etiquettes={'cruelle': 2})
        ennemi = self.combattant('bot', nombre=10)
        for n in range(1, 7):
            self.speciale(g, 'sauvageon', n, self.config.ordre_blocs[(n - 1) % 4])
            self.assertEqual(self.malus(ennemi, g), 15 if n >= 5 else 0)
        fiche = self.progression.charger()
        fiche['j1:general1']['etiquettes']['cruelle'] = 1
        self.progression.sauvegarder(fiche)
        self.assertEqual(self.malus(ennemi, g), Fraction(15, 2))
        fiche['j1:general1']['points_commandement'] = 0
        self.progression.sauvegarder(fiche)
        self.assertEqual(self.malus(ennemi, g), 0)
        fiche['j1:general1']['points_commandement'] = 15
        self.progression.sauvegarder(fiche)
        (g['chemin'] / 'info/etiquettes_actives.txt').write_text('')
        self.assertEqual(self.malus(ennemi, g), 0)

    def test_cruelle_pertes_figees_pendant_duel_et_recomptees_au_suivant(self):
        a = self.combattant(nombre=0, etiquettes={'cruelle': 1})
        b = self.combattant('bot', nombre=0, etiquettes={'cruelle': 1})
        for g in (a, b):
            for n in range(5):
                self.speciale(g, 'sauvageon', n)
        with self.combats.effets_moral_duel(a, b):
            attendu = {('j1', 'general1'): 10, ('bot', 'general1'): 10}
            self.assertEqual(self.combats._MALUS_MORAL_DUEL.get(), attendu)
            shutil.rmtree(a['chemin'] / 'avant/sauvageon0')
            self.assertEqual(self.combats._MALUS_MORAL_DUEL.get(), attendu)
        self.assertEqual(self.malus(b, a), 0)
        self.assertEqual(self.malus(a, b), 10)

    def test_qg_compte_seul_sans_cumul_et_reevalue_sans_recharger_pc(self):
        qg = self.combattant(nombre=0, etiquettes={'cruelle': 1})
        allie = self.combattant('j2', place='2', nombre=0, pc=100)
        ennemi = self.combattant('bot', nombre=10)
        for g, nombre in ((qg, 4), (allie, 5)):
            for n in range(nombre):
                self.speciale(g, 'sauvageon', n)
        self.speciale(allie, 'messager_du_QG', bloc='arriere')
        (qg['chemin'] / 'info/QG.txt').touch()
        with self.contexte():
            self.assertEqual(self.malus(ennemi, allie), 0)
            self.speciale(qg, 'sauvageon', 4)
            self.assertEqual(self.malus(ennemi, qg), 10)  # PC personnels, une seule fois.
            with self.combats.effets_moral_duel(ennemi, allie):
                self.assertEqual(self.combats._MALUS_MORAL_DUEL.get()[('bot', 'general1')], 15)
                shutil.rmtree(qg['chemin'] / 'avant/sauvageon4')
                self.assertEqual(self.combats._MALUS_MORAL_DUEL.get()[('bot', 'general1')], 15)
            self.assertEqual(self.malus(ennemi, allie), 0)
            self.speciale(qg, 'sauvageon', 4)
            self.combats.desactiver_qg_retraite(qg)
            self.assertEqual(self.malus(ennemi, allie), 0)

    def test_zombie_roulette_exacte_apres_acquisition_et_gains_naturels(self):
        fiche = support.ProgressionFinale().fiche(niveau=24, etat_zombie=True,
            niveaux_zombie=3, etiquettes={'mort_vivant': 2}, evolution_apprise=201)
        avant = deepcopy(fiche)
        recompenses = Counter()
        for tirage in range(1, 81):
            rng = Mock(randint=Mock(return_value=tirage))
            apres, recompense = self.progression.monter_niveau(fiche, rng)
            rng.randint.assert_called_once_with(1, 80)
            recompenses[recompense[0]] += 1
            self.assertEqual(apres['points_commandement'], fiche['points_commandement'] + 1 + (tirage > 70))
            self.assertEqual(self.progression.capacite_maximale(apres), 28 if tirage <= 70 else 27)
            self.assertEqual(apres['etiquettes']['mort_vivant'], 2)
            self.assertEqual(apres['evolution_apprise'], 201)
            self.assertIsNone(apres['dernier_niveau']['supplementaire'])
        self.assertEqual(recompenses, {'capacite_armee': 70, 'maitrise_commandement': 10})
        self.assertEqual(fiche, avant)

    def test_migration_zombie_persistante_sans_tirage_ni_pc_retroactifs(self):
        g = self.combattant(nombre=0)
        ancien = support.ProgressionFinale().fiche(etat_zombie=True, niveaux_zombie=7, niveau=12)
        chemin = self.config.game_path / '.systeme/progression.json'
        chemin.write_text(json.dumps({'j1:general1': ancien}))
        with patch.object(self.progression.aleatoire_progression, 'randint', side_effect=AssertionError):
            migre = self.progression.charger()['j1:general1']
            self.assertEqual(migre['places_zombie'], 14)
            self.assertEqual(migre['points_commandement'], ancien['points_commandement'])
            self.assertEqual(self.progression.capacite_maximale(migre), 34)
            contenu = chemin.read_bytes()
            self.assertEqual(self.progression.charger()['j1:general1'], migre)
            self.assertEqual(chemin.read_bytes(), contenu)
        apres, _ = self.progression.monter_niveau(migre, Mock(randint=lambda a, b: a))
        self.assertEqual(self.progression.capacite_maximale(apres), 35)
        self.assertEqual(apres['points_commandement'], ancien['points_commandement'] + 1)

    def test_recu_zombie_et_rapport_sans_double_gain_sur_reprise(self):
        g = self.combattant(nombre=0)
        profils = self.progression.charger()
        profils['j1:general1'].update(etat_zombie=True, niveaux_zombie=0, progression_combat=1)
        self.progression.sauvegarder(profils)
        self.etat.sauvegarder_cycle_survie(dict(tour=1, phase='resolution'), self.profil)
        self.rapports.preparer_activites(self.profil, 1)
        rng = Mock(randint=Mock(return_value=100))
        self.assertTrue(self.progression.valider_evenement(g, 'combat', 'zombie', rng))
        fiche = self.progression.charger()['j1:general1']
        self.assertEqual(fiche['points_commandement'], 22)
        self.assertEqual(fiche['places_zombie'], 1)
        self.assertEqual(fiche['progressions_validees']['combat:zombie']['bilan']['zombie'], ['maitrise_commandement', 1])
        rapport = self.config.game_path / 'village/j1/hotel_de_ville/rapport_activites.txt'
        texte = rapport.read_bytes()
        self.assertIn('roulette zombie', texte.decode())
        self.assertIn('capacité de l’armée : 21 places', texte.decode())
        self.assertFalse(self.progression.valider_evenement(g, 'combat', 'zombie', rng))
        rng.randint.assert_called_once_with(1, 100)
        self.assertEqual(rapport.read_bytes(), texte)
        self.assertEqual(self.progression.charger()['j1:general1'], fiche)

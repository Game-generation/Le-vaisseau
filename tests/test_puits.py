"""Ce que l'attraction d'une planète coûte ou fait gagner."""

import unittest
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import detours as DT
from chantier import puits as PU
from chantier.carriere import Carriere
from chantier.spatial3d import norme, sub

TERRE = PU.ASTRES["Terre"]


def par_nom(*a):
    return {x.nom: x for x in PU.manoeuvres(*a)}


class Puits(unittest.TestCase):
    def test_un_moteur_faible_ne_peut_que_monter_en_spirale(self):
        r = par_nom(TERRE, 3000.0, 1e-3)
        self.assertEqual(set(r), {"spirale"})
        self.assertGreater(r["spirale"].elan, 3000.0)   # la planète lui coûte

    def test_un_moteur_fort_gagne_a_plonger(self):
        r = par_nom(TERRE, 4000.0, 1.0)
        self.assertLess(r["plongée"].elan, r["directe"].elan)
        self.assertLess(r["plongée"].elan, 4000.0)      # la planète lui rapporte

    def test_partir_a_peine_vaut_mieux_sans_plonger(self):
        self.assertEqual(PU.meilleure(TERRE, 500.0, 1.0).nom, "directe")

    def test_une_poussee_longue_se_partage_en_plusieurs_passages(self):
        fort, moyen = (par_nom(TERRE, 4000.0, a)["plongée"] for a in (10.0, 0.4))
        self.assertEqual(fort.passages, 1)
        self.assertGreater(moyen.passages, 1)
        self.assertGreater(moyen.secondes, fort.secondes)

    def test_depuis_une_orbite_basse_on_retrouve_les_valeurs_connues(self):
        """Orbite à 300 km : se libérer demande 3,2 km/s d'un coup et 7,7 en spirale."""
        bas = TERRE._replace(port=TERRE.rayon + 3.0e5)
        r = par_nom(bas, 0.0, 10.0)
        self.assertAlmostEqual(r["spirale"].elan, 7730, delta=30)
        self.assertAlmostEqual(r["directe"].elan, 3200, delta=30)

    def test_sans_astre_rien_ne_change(self):
        self.assertEqual(PU.meilleure(None, 3000.0, 1.0).elan, 3000.0)

    def test_le_temps_permis_limite_le_choix(self):
        self.assertEqual(PU.meilleure(TERRE, 4000.0, 1.0, temps=10000.0).nom, "directe")


class Montee(unittest.TestCase):
    """De la Terre à la Lune avec un moteur faible."""

    def setUp(self):
        self.c = Carriere("a")
        self.c.partir()
        B3.ouvrir(self.c)

    def terre(self):
        x = self.c.vie["solaire"]
        return norme(sub(tuple(x["position"]), tuple(B3._terre_et_lune(self.c, x)[0][0])))

    def test_seul_un_moteur_faible_tourne(self):
        self.assertAlmostEqual(PU.spirale("Terre", "Lune", 1e-3), 978, delta=5)
        self.assertIsNone(PU.spirale("Terre", "Lune", 1.0))
        self.assertIsNone(PU.spirale("Terre", "Mars", 1e-3))

    def test_la_spirale_finit_sur_la_lune(self):
        terre, lune = B3._port(self.c, "Terre", 10), B3._port(self.c, "Lune", 10)
        lieu, _ = PU.place("Terre", "Lune", 0.0, 1e-3, terre, lune)
        self.assertLess(norme(sub(lieu, tuple(lune[0]))), 4e7)   # son orbite n'est pas un cercle parfait

    def test_le_vaisseau_monte_sans_quitter_la_terre(self):
        c, vus = self.c, []
        for _ in range(6):
            B3.avancer(c, 1440)
            vus.append(self.terre())
        self.assertEqual(vus, sorted(vus))
        self.assertTrue(1.0e8 < vus[0] < vus[-1] < 3.844e8)

    def test_le_vaisseau_tourne_avec_son_orbite(self):
        """Il garde son cap sans le reprendre sans cesse : le calcul avance par grands pas."""
        B3.avancer(self.c, 1440)
        with patch.object(B3, "_pas_de_vol", wraps=B3._pas_de_vol) as pas:
            for _ in range(12):
                B3.avancer(self.c, 30)
        self.assertLessEqual(pas.call_count, 15)
        self.assertLess(B3._cap_a_prendre(self.c), 0.05)

    def test_moteurs_coupes_on_ne_monte_plus(self):
        c = self.c
        B3.avancer(c, 1440)
        avant, haut = c.vie["solaire"]["arrivee"], self.terre()
        DT.retarder(c, 2)
        self.assertAlmostEqual(c.vie["solaire"]["arrivee"], avant + 2 * 86400.0, delta=1.0)
        B3.avancer(c, 1440)
        self.assertAlmostEqual(self.terre(), haut, delta=2e6)

    def test_la_partie_se_reprend_en_pleine_montee(self):
        c = self.c
        B3.avancer(c, 1440)
        d = Carriere.importer(c.exporter())
        self.assertEqual(d.vie["solaire"]["spirale"], c.vie["solaire"]["spirale"])

    def test_la_carte_montre_la_spirale(self):
        B3.avancer(self.c, 1440)
        vol = DT.position(self.c)
        self.assertEqual(vol["phase"], "montée en spirale")
        self.assertTrue(all(norme(sub(q, tuple(B3._port(self.c, "Terre", j)[0]))) < 4.3e8 for j, q in vol["route"]))

    def test_le_plan_et_le_vol_disent_la_meme_duree(self):
        prevu = self.c.mission["plan"]["jours"] * 86400.0
        B3.avancer(self.c, 60)
        self.assertAlmostEqual(self.c.vie["solaire"]["arrivee"], prevu, delta=0.08 * prevu)


if __name__ == "__main__":
    unittest.main()

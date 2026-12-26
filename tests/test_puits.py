"""Ce que l'attraction d'une planète coûte ou fait gagner."""

import unittest

from chantier import puits as PU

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


if __name__ == "__main__":
    unittest.main()

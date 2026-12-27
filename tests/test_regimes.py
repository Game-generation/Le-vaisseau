"""Un vol qui change de régime : pousser fort aux deux bouts, doucement entre les deux."""

import unittest
from math import inf

from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.bord3d import _port
from chantier.spatial3d import norme

JOUR = 86400.0


class Regimes(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("a")

    def bouts(self, jour, duree, de="Terre", vers="Mars"):
        p, v = _port(self.c, de, jour)
        q, w = _port(self.c, vers, jour + duree)
        return tuple(p), tuple(v), tuple(q), tuple(w), duree * JOUR

    def test_sans_regime_fort_rien_ne_change(self):
        b = self.bouts(100, 260)
        self.assertEqual(TF.lancer(*b, 1e-3, 0.0)[:3], TF.deux_poussees(*b, 1e-3))

    def test_le_regime_fort_soulage_le_faible_aux_deux_bouts(self):
        b = self.bouts(100, 260)
        un, deux, *_ = TF.lancer(*b, 1e-3, 0.0)
        un1, deux1, _, coup, _ = TF.lancer(*b, 1e-3, 1000.0)
        un2, deux2, _, _, frein = TF.lancer(*b, 1e-3, 0.0, 1000.0)
        self.assertAlmostEqual(coup, 1000.0)
        self.assertAlmostEqual(frein, 1000.0)
        self.assertLess(un1, un - 0.8 * 1000.0 / 1e-3)
        self.assertLess(deux2, deux - 0.8 * 1000.0 / 1e-3)

    def test_un_regime_fort_ne_donne_jamais_plus_qu_il_ne_faut(self):
        b = self.bouts(140, 160)   # assez près pour que l'inclinaison de Mars se corrige dès le départ
        un, deux, dv, coup, frein = TF.lancer(*b, 1e-3, 1e6, 1e6)
        self.assertLess(un + deux, 0.02 * b[-1])
        self.assertAlmostEqual(coup, norme(dv), delta=20.0)
        self.assertLess(frein, 2e4)

    def test_un_trajet_trop_court_pour_le_faible_devient_possible(self):
        b = self.bouts(180, 140)
        self.assertEqual(TF.lancer(*b, 8e-4, 0.0)[0], inf)
        un, deux, *_ = TF.lancer(*b, 8e-4, 6000.0, 8000.0)
        self.assertLess(un + deux, b[-1])


if __name__ == "__main__":
    unittest.main()

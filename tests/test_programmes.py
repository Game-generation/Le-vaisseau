"""Les programmes de propulsion : plusieurs voies vers une même découverte, selon la partie."""
import json
import unittest

from societe import ecrans as E
from societe import programmes as PG
from societe.catalogue import org
from technologies.catalogue import TECHNOS
from tests.test_populations import partie


def voie(s, id_, porteur, suite, lieu="terre"):
    s.setdefault("voies", {})[id_] = {"porteur": porteur, "lieu": lieu, "apports": {}, "suite": suite}


class Former(unittest.TestCase):
    def setUp(self):
        self.s, self.m, self.monde = partie("programmes")

    def test_personne_ne_forme_un_programme_seul(self):
        for p in PG.former(self.s):
            self.assertGreaterEqual(len(p["apports"]), PG.APPORTS)
            self.assertTrue(set(p["apports"].values()) - {p["porteur"]})
        for x in self.s["ententes"]:
            self.s["ententes"][x] = -100
        self.assertEqual(PG.former(self.s), [])

    def test_les_voies_different_d_une_partie_a_l_autre(self):
        portraits = {json.dumps([sorted(p["apports"]) for p in PG.former(partie(g)[0])]) for g in ("a", "b", "c", "d")}
        self.assertGreater(len(portraits), 2)

    def test_une_loi_ouvre_une_voie(self):
        s = self.s
        for e in s["orgs"].values():
            e["politiques"] = []
        for x in s["ententes"]:
            s["ententes"][x] = 50
        sans = {k for p in PG.former(s) for k in p["apports"]}
        for e in s["orgs"].values():
            e["politiques"] = ["ecole_payante"]
        avec = {k for p in PG.former(s) for k in p["apports"]}
        self.assertNotIn("elite", sans)
        self.assertIn("elite", avec)

    def test_un_apport_qui_ne_convient_pas_n_aide_pas(self):
        theorie = next(i for i in PG.liees() if TECHNOS[i].palier == 4)
        self.assertEqual(PG.force({"apports": {"maison": "x"}}, theorie), 1)
        self.assertGreater(PG.force({"apports": {"elite": "x"}}, theorie), 1)
        etranger = next(i for i, t in TECHNOS.items() if i not in PG.liees())
        self.assertEqual(PG.elan(self.s, etranger), 1)


class Heriter(unittest.TestCase):
    """La même découverte ne laisse pas le même monde selon la voie."""

    def setUp(self):
        self.s, self.m, self.monde = partie("programmes")
        self.s["programmes"] = PG.former(self.s) or [{"porteur": o, "lieu": org(self.s, o).lieu, "apports": {"onu": o}} for o in list(self.s["orgs"])[:1]]

    def test_l_ecran_dit_par_quelle_voie(self):
        s, m = self.s, self.m
        for _ in range(48):
            from chantier import histoire as H
            from societe import reseau as R
            H.avancer(m)
            self.monde.avancer(1)
            R.avancer(s, m, self.monde)
        self.assertTrue(s["voies"])
        self.assertIn("PAR QUELLE VOIE", E.recherche(s))
        self.assertEqual(json.loads(json.dumps(s["voies"])), s["voies"])
        self.assertGreater(len({v["suite"] for v in s["voies"].values()}), 1)
        for id_, v in s["voies"].items():
            self.assertIn(id_, PG.liees())
            self.assertIn(v["suite"], {None, *PG.SUITES})


if __name__ == "__main__":
    unittest.main()

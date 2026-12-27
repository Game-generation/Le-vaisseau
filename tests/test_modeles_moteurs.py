"""Les modèles de moteurs : justes devant les études publiées, honnêtes sur l'énergie, et montés sur un vrai vaisseau."""
import json
import unittest

from chantier import contenu as C
from chantier import interface as I
from chantier import modeles_moteurs as MM
from chantier import procedes as PCD
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from technologies.catalogue import TECHNOS, libelle_effet

G = 9.80665e-3   # km/s par seconde d'impulsion spécifique


def tous():
    return [(t, p) for t, ps in MM.PROCEDES.items() for p in ps.values()]


def taille(p):
    """Une masse à laquelle il marche."""
    return max(MM.REFERENCE.get(p.tuile, 1), PCD.pieces_mini(p)) * PCD.masse(p.tuile)


def equiper(c, type_, n=1):
    for i in range(n):
        c.vaisseau.placer((50 + 2 * i, 50), type_, "titane")
    c._actualiser()
    return c


class Etudes(unittest.TestCase):
    """Chaque nombre attendu vient d'une étude citée dans docs/moteurs.md. L'écart permis dit ce que vaut le modèle."""

    def proche(self, calcule, publie, ecart):
        self.assertLess(abs(calcule / publie - 1), ecart, f"{calcule:.4g} au lieu de {publie:.4g}")

    def test_coeur_solide(self):
        for tonnes, mw in ((1.73, 161.6), (3.305, 555)):          # deux moteurs NERVA, sans écran
            self.proche(MM.puissance_coeur(tonnes, 1.08, 250), mw, 0.02)
        for T, isp in ((2756, 899.6), (2794, 911.5), (2682, 885.4), (2734, 900)):
            self.proche(MM.jet_thermique(T), isp * G, 0.03)
        for tonnes, mw in ((1.45, 160), (3.327, 513)):            # tungstène et céramique
            self.proche(MM.puissance_coeur(tonnes, 0.60, 188), mw, 0.02)

    def test_lit_de_particules(self):
        for tonnes, kn in ((1.5, 441.3), (2.5, 735.5), (8.3, 2451.6)):   # Timberwind 45, 75 et 250
            r = MM._thermique(tonnes, T=3200, critique=0.03, par_tonne=1450, blindage=0)[0]
            self.proche(r.poussee, kn, 0.05)
            self.proche(r.ejection, 1000 * G, 0.03)

    def test_oxygene_dans_la_tuyere(self):
        nu, un, trois = MM.PROCEDES["moteur_nucleaire"]["postcombustion"].regimes(9.5)
        for r, isp, fois in ((un, 725 / 900, 1.611), (trois, 588 / 900, 2.616)):
            self.proche(r.ejection / nu.ejection, isp, 0.06)
            self.proche(r.poussee / nu.poussee, fois, 0.06)

    def test_coeurs_de_gaz(self):
        r = MM.PROCEDES["moteur_nucleaire"]["gazeux"].regimes(100)[0]
        self.assertTrue(3000 * G < r.ejection < 5000 * G)
        r = MM.PROCEDES["moteur_nucleaire"]["ampoule"].regimes(40)[0]
        self.assertTrue(1500 * G < r.ejection < 3000 * G)

    def test_moteurs_electriques(self):
        rendement = lambda tuile, id_, v: MM.rendement_ions(v, *(MM.PROCEDES[tuile][id_].valeurs[k] for k in ("masse", "cout", "chaine")))
        self.proche(rendement("moteur_ionique", "grilles", 4155 * G), 0.235 * 4155 * G / 2 / 7.3, 0.05)   # NEXT-C
        self.proche(rendement("moteur_hall", "xenon", 2900 * G), 0.6 * 2900 * G / 2 / 12.5, 0.05)         # AEPS
        for isp, publie in ((2020, 0.61), (2340, 0.63), (2570, 0.63)):                                    # X3, 75 à 101 kW
            self.proche(rendement("moteur_hall", "xenon", isp * G), publie, 0.08)
        self.proche(rendement("moteur_magnetoplasma", "ondes", 4900 * G), 0.72, 0.05)                     # VX-200
        self.proche(rendement("moteur_magnetoplasma", "ondes", 2000 * G), 0.50, 0.05)
        for v in (60, 100):
            self.assertGreater(rendement("moteur_magnetoplasma", "induction", v), 0.4)

    def test_fragments(self):
        seuls, hydrogene = MM.PROCEDES["moteur_fragments"]["hydrogene"].regimes(113.4)
        self.proche(seuls.puissance, 1000, 0.02)
        self.proche(seuls.poussee * 1000, 43, 0.02)
        self.proche(hydrogene.poussee * 1000, 4651, 0.02)

    def test_explosions(self):
        r = MM.PROCEDES["plateau_impulsion"]["plaque"].regimes(91)[0]      # module de 10 m
        self.proche(r.poussee, 3500, 0.02)
        self.proche(r.ejection, 1850 * G, 0.02)
        r = MM.PROCEDES["plateau_impulsion"]["champ"].regimes(199.6)[0]
        self.proche(r.poussee, 642, 0.02)

    def test_fusion(self):
        r = MM.PROCEDES["moteur"]["plasma_inverse"].regimes(9.4)[0]
        self.assertTrue(0.75 < r.jet / 9.4 < 1.25)                         # Direct Fusion Drive, en kW par kilo
        self.assertTrue(all(1606 * G * 0.99 < r.ejection < 5722 * G for r in MM.PROCEDES["moteur_pulse"]["manchon"].regimes(19)))

    def test_voiles(self):
        miroir, = MM.PROCEDES["voile_solaire"]["miroir"].regimes(3.2)      # 640 000 m2, comme une voile de 800 m de côté
        self.proche(miroir.poussee * 1000, 5, 0.06)
        cables, = MM.PROCEDES["voile_solaire"]["electrique"].regimes(0.2)
        self.proche(cables.poussee * 1000, 1, 0.01)


class Physique(unittest.TestCase):
    def test_aucun_moteur_ne_cree_d_energie(self):
        for t, p in tous():
            for r in p.regimes(taille(p)):
                self.assertLessEqual(r.ejection, MM.LUMIERE * 1.0000001, (t, p.id))
                if r.ejection and r.puissance:
                    self.assertLessEqual(r.jet, r.puissance * 1.0001, (t, p.id, r.nom))

    def test_pousser_plus_fort_coute_de_la_vitesse(self):
        for t, p in tous():
            jets = sorted((r for r in p.regimes(taille(p)) if r.ejection and "arc" not in r.nom), key=lambda r: -r.ejection)
            for vite, lent in zip(jets, jets[1:]):
                self.assertGreaterEqual(lent.debit, vite.debit, (t, p.id))

    def test_un_moteur_electrique_perd_a_ralentir_son_jet(self):
        a, b, c = MM.PROCEDES["moteur_ionique"]["grilles"].regimes(5.8)
        self.assertTrue(a.jet > b.jet > c.jet)
        self.assertLess(c.poussee / a.poussee, a.ejection / c.ejection)

    def test_la_taille_compte(self):
        par_tonne = lambda t, i, m: MM.PROCEDES[t][i].regimes(m)[0].jet / m
        for t, i, petit, grand in (("moteur_nucleaire", "solide", 9.5, 95), ("moteur", "bore", 9.4, 94), ("moteur_fragments", "poussiere", 70, 300), ("plateau_impulsion", "plaque", 40, 400)):
            self.assertGreater(par_tonne(t, i, grand), 1.1 * par_tonne(t, i, petit), i)
        self.assertAlmostEqual(par_tonne("moteur_ionique", "grilles", 6), par_tonne("moteur_ionique", "grilles", 600))   # on en met plus, c'est tout
        self.assertEqual(MM.PROCEDES["moteur_nucleaire"]["gazeux"].regimes(20), [])
        self.assertAlmostEqual(MM.PROCEDES["moteur_nucleaire"]["gazeux"].mini(), 30, delta=0.1)
        un, dix = (MM.PROCEDES["voile_laser"]["laser"].regimes(m)[0].poussee for m in (5, 50))
        self.assertEqual(un, dix)   # deux voiles se partagent le même faisceau

    def test_la_fiche_sort_du_modele(self):
        for t in MM.PROCEDES:
            r, kn = MM.fiche(t, C.masse_de_serie(t))
            f = C.TUILES[t]
            self.assertAlmostEqual((f.get("poussee") or f["jet"]) / kn, 1, places=3)
            self.assertAlmostEqual(f.get("ejection", 0), r.ejection, delta=1e-3 * r.ejection + 1e-9)


class ABord(unittest.TestCase):
    def test_chaque_variante_a_sa_technologie(self):
        vues = set()
        for t, p in tous():
            self.assertIn(p.appui, ("mesuré", "étude", "hypothèse"))
            if p is MM.defaut(t):
                self.assertIsNone(p.techno)
                continue
            self.assertNotIn(p.techno, vues)
            vues.add(p.techno)
            cle = f"{t}.procede"
            self.assertIn(cle, TECHNOS[p.techno].vaisseau, p.techno)
            self.assertIn("monter une autre version", libelle_effet(cle, 1))
            self.assertNotEqual(TECHNOS[p.techno].installation, "monde")
        self.assertEqual(vues, {k for k, t in TECHNOS.items() if any(e.endswith(".procede") for e in t.vaisseau)})

    def test_le_vaisseau_de_depart_ne_change_pas(self):
        c = Carriere(3)
        self.assertFalse([k for k in c.vaisseau.effets if k.startswith("moteur_ionique")])

    def test_changer_de_coeur(self):
        c = equiper(Carriere(3), "moteur_nucleaire", 2)
        avant = PR.caracteristiques(c, "nucleaire")
        with self.assertRaisesRegex(Interdit, "installer"):
            PCD.changer(c, "nucleaire", "particules")
        c.bord.etats["coeur_particules"] = C.MAITRISE
        c.bord.installees.add("coeur_particules")
        jour = c.jour
        maud = max((n for n, p in c.equipage.items() if p["specialite"] == "machines"), key=lambda n: c.equipage[n]["technique"])
        c.equipage[maud]["technique"] = 900
        PCD.changer(c, "nucleaire", "particules")
        self.assertEqual(c.jour - jour, PCD.JOURS)
        apres = PR.caracteristiques(c, "nucleaire")
        self.assertGreater(apres["poussee"], 1.8 * avant["poussee"])
        self.assertGreater(apres["ejection"], avant["ejection"])
        self.assertLess(apres["duree"], avant["duree"] / 5)
        relu = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(relu.vaisseau.procedes, {"moteur_nucleaire": "particules"})
        self.assertAlmostEqual(PR.caracteristiques(relu, "nucleaire")["poussee"], apres["poussee"])
        self.assertEqual(c.vaisseau.copie().procedes, c.vaisseau.procedes)

    def test_trop_petit(self):
        c = equiper(Carriere(3), "moteur_fragments", 1)
        self.assertEqual(PR.caracteristiques(c, "fragments")["poussee"], 0)
        self.assertIn("trop petit", PR._panne(c, "fragments"))
        n = PCD.pieces_mini(MM.defaut("moteur_fragments"))
        c = equiper(Carriere(3), "moteur_fragments", n)
        self.assertGreater(PR.caracteristiques(c, "fragments")["poussee"], 0)
        c = equiper(Carriere(3), "moteur_nucleaire", 1)
        c.bord.installees.add("coeur_gazeux")
        with self.assertRaisesRegex(Interdit, "[Tt]rop petit"):
            PCD.changer(c, "nucleaire", "gazeux")

    def test_les_regimes_que_lit_le_calcul_de_vol(self):
        for tuile, n in (("moteur_ionique", 0), ("moteur_nucleaire", 2), ("moteur_fragments", 8), ("plateau_impulsion", 4), ("moteur", 3), ("voile_solaire", 1)):
            c = equiper(Carriere(3), tuile, n)
            for id_ in MM.PROCEDES[tuile]:
                c.vaisseau.procedes[tuile] = id_
                c._actualiser()
                x = PR.caracteristiques(c, C.TUILES[tuile]["famille"])
                if not PCD.regimes(c.vaisseau, tuile):
                    self.assertEqual(x["regimes"], [])
                    continue
                self.assertGreater(x["masse"], 0)
                self.assertEqual(len(x["regimes"]), len(PCD.regimes(c.vaisseau, tuile)))
                base = x["regimes"][0]
                self.assertAlmostEqual(base["poussee"], x["poussee"])
                self.assertAlmostEqual(base["ejection"], x["ejection"])
                for r, modele in zip(x["regimes"], PCD.regimes(c.vaisseau, tuile)):
                    self.assertAlmostEqual(r["poussee"] / base["poussee"], modele.poussee / PCD.regimes(c.vaisseau, tuile)[0].poussee)
                    self.assertIn(r["source"], ("moteur", "bord", "dehors"))
        self.assertEqual(PR.caracteristiques(equiper(Carriere(3), "plateau_impulsion", 4), "explosions")["regimes"][0]["impulsions"]["secondes"], 0.86)
        c = equiper(Carriere(3), "moteur_fragments", 8)
        c.vaisseau.procedes["moteur_fragments"] = "hydrogene"
        c._actualiser()
        self.assertEqual([r["carburant"] for r in PR.caracteristiques(c, "fragments")["regimes"]], ["moteur_fragments", "hydrogene"])

    def test_les_technologies_s_ajoutent_au_procede(self):
        c = equiper(Carriere(3), "moteur_nucleaire", 2)
        seul = c.vaisseau.facteur("moteur_nucleaire", "poussee")
        v = c.vaisseau
        v.effets = PCD.appliquer(v, {"moteur_nucleaire.poussee": 10})
        self.assertAlmostEqual(v.facteur("moteur_nucleaire", "poussee"), 1.1 * seul)

    def test_le_document_suit_le_calcul(self):
        with open("docs/moteurs.md", encoding="utf-8") as f:
            self.assertIn(PCD.tableau(), f.read(), "python3 -m chantier.procedes, puis recopier le tableau")

    def test_les_ecrans(self):
        c = equiper(Carriere(3), "moteur_nucleaire", 2)
        for commande, attendu in (("procedes", "Lit de particules"), ("procedes tout", "Jet de pions"), ("moteurs", "procédé : cœur de graphite")):
            self.assertIn(attendu, I.executer(c, commande)[1])
        self.assertIn("installer", I.executer(c, "procede nucleaire particules")[1])


if __name__ == "__main__":
    unittest.main()

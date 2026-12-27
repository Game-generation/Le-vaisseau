"""Plusieurs adversaires dans une même bataille, et le convoi que l'on protège.

Chaque adversaire est un vrai vaisseau : sa place, son élan, ses tubes, sa chaleur, ses yeux, et ce qu'il croit savoir de nous.
Les règles d'espace.py, regards.py, veille.py et escadrille.py parlent toujours de « lui » : ici, on dit duquel il s'agit.
Hors d'une règle qui les passe en revue, « lui » est celui que le bord vise.

Les adversaires se parlent : ce que l'un voit, les autres l'apprennent, et deux paires d'yeux écartées mesurent mieux
notre distance. Leur défense couvre leurs voisins, puisqu'elle tire sur tout ce qui passe à sa portée.
"""

from math import cos, hypot, radians, sin, sqrt

from .mobile import Mobile
from .moteur import ECHELLE, OrdreInvalide

LETTRES = "EFGHIJKL"     # l'adversaire E tire les salves E1, E2… ; F, les salves F1, F2…
SORTIES = ("detruit", "rupture", "retourne", "treve")   # ce qui met un adversaire hors du combat, pas nous
SOURD = 500              # au-delà de cette perte d'électronique, sur 1000, il n'entend plus les siens
MIEUX = .6               # un officier ne change de cible que pour une autre nettement plus pressante
FORMATION = 800, 3200    # km : l'écart entre un meneur et ceux qui l'accompagnent
ACC_CARGO = .0005        # km/s² : un cargo chargé suit comme il peut
RANG = 60                # km entre deux cargos ; ils se serrent d'autant plus que nous couvrons le convoi

# Un petit engin sans équipage, qui suit un meneur : ce que vaut, en vrai, une force de plus dans une mission.
SUIVEUR = {"nom": "suiveur", "defense": 1, "esquive": 850, "degats": 300, "avance": 1, "rupture": 0, "piratable": ECHELLE, "intrusion": 90,
           "texte": "un petit engin sans équipage, qui suit son meneur et lui obéit"}
FICHE_SUIVEUR = {"masse": 60, "acc": 14, "missiles": 4, "tubes": 1, "recharge": 300, "contre": 4, "canaux": 1, "rapprochee": 0, "montures": ("canon_court",), "cap": "approche"}
BLINDAGE_SUIVEUR = 4500  # part des dégâts qui passe, sur 1000 : un coup qui ébrèche un chasseur éventre 60 tonnes

# Ce que chaque adversaire a en propre. Bataille lit et écrit ces noms chez celui dont on parle.
CHAMPS = ("adversaire", "lui", "armes", "renfort", "controle", "ennemi", "eux", "f", "cap_lui", "tubes_lui", "sourd", "montures_lui", "acc_lui", "jet_lui", "pret_lui",
          "_salves_lui", "vision_lui", "piste_lui", "piste_nous", "_trace_lui", "_trace_nous", "_doute_lui", "_doute_nous", "vu_lui", "vu_nous", "lot_lui", "lot_lui_t",
          "dupe", "chaud_lui", "_lots_lui", "solution", "solution_lui")


class Adversaire:
    """L'état d'un adversaire : les CHAMPS, son rang, et comment il est sorti du combat."""

    def __init__(self, n=0, suit=None):
        self.n, self.id, self.suit, self.fin = n, LETTRES[n], suit, None      # suit : son meneur, s'il en a un


class Cargo(Mobile):
    """Un vaisseau du convoi. Il tient sa place à côté de nous, à la mesure de ses moteurs."""

    def __init__(self, id_, nous, ox, oy):
        super().__init__(nous.x + ox, nous.y + oy, nous.vx, nous.vy)
        self.id, self.ox, self.oy, self.perdu = id_, ox, oy, False

    def suivre(self, nous):
        dx, dy, vx, vy = self.vers(nous)
        dx, dy = dx + self.ox, dy + self.oy
        d = hypot(dx, dy)
        if d < 1 and hypot(vx, vy) < ACC_CARGO:
            return self.avancer()
        v = sqrt(ACC_CARGO * d)
        wx, wy = vx + (dx / d * v if d else 0), vy + (dy / d * v if d else 0)
        w = hypot(wx, wy) or 1
        self.avancer(wx / w * min(ACC_CARGO, w), wy / w * min(ACC_CARGO, w))


class _Sur:
    """Le temps d'un « with », on parle de cet adversaire-là."""
    __slots__ = ("b", "a")

    def __init__(self, b, a):
        self.b, self.a = b, a

    def __enter__(self):
        self.b._pile.append(self.b._a)
        self.b._a = self.a

    def __exit__(self, *_):
        avant = self.b._pile.pop()
        self.b._a = avant if self.b._pile else self.b.vise


def _champ(nom):
    def lire(self):
        return getattr(self._a, nom)

    def ecrire(self, v):
        setattr(self._a, nom, v)
    return property(lire, ecrire)


class Adversaires:
    """La part de Bataille qui tient la liste des adversaires, celui que l'on vise, et le convoi."""

    def _ouvrir_la_liste(self):
        self._a = self.vise = Adversaire()
        self._pile, self.adversaires, self.vifs = [], [self._a], [self._a]      # vifs : ceux qui se battent encore
        self.vise_a_la_main = False                  # le capitaine a choisi la cible : l'officier n'en change plus
        self.convoi = []

    def _sur(self, a):
        return _Sur(self, a)

    def _de(self, *adresse):
        """Chaque adversaire a ses hasards ; ceux du premier ne dépendent pas des autres."""
        return super()._de(*adresse) if not self._a.n else super()._de(self._a.id, *adresse)

    @property
    def plusieurs(self):
        return len(self.vifs) > 1

    def _nommer(self, a):
        return f"{a.lui['nom']} {a.id}" if len(self.adversaires) > 1 else a.lui["nom"]

    # --- Qui l'on vise ---------------------------------------------------------------------------------
    def _adverse(self, id_):
        a = next((a for a in self.vifs if a.id == id_), None)
        if not a:
            raise OrdreInvalide("Adversaires en face : " + ", ".join(a.id for a in self.vifs) + ".")
        return a

    def _de_preference(self, a):
        """Cet adversaire s'il se bat encore, sinon celui que le bord vise."""
        return a if a and not a.fin else self.vise

    def _designer(self, a):
        self.vise = a
        if not self._pile:
            self._a = a

    def _changer_de_cible(self, id_):
        a = self._adverse(id_)
        if a is not self.vise:
            self._designer(a)
            self._noter(f"Cible désignée : le {self._nommer(a)}.")

    def _urgence(self, a):
        """Plus c'est petit, plus il presse : près de nous, déjà entamé, encore sous nos yeux, à la tête des autres."""
        entame = a.ennemi if self.mesures()["niveau"] > 1 else ECHELLE
        meneur = a.lui["rupture"] and any(x.suit is a for x in self.vifs)      # qu'il cède, et les siens cèdent avec lui
        return self.nous.distance(a.piste_lui or a.eux) * (.5 + entame / 2 / ECHELLE) * (3 if a.piste_lui else 1) * (.5 if meneur else 1)

    def _meilleure_cible(self):
        """Ce que l'officier de tir viserait. Il ne contredit pas le capitaine, et ne papillonne pas."""
        if not self.plusieurs or self.vise_a_la_main:
            return self.vise
        mieux = min(self.vifs, key=self._urgence)
        return mieux if self._urgence(mieux) < MIEUX * self._urgence(self.vise) else self.vise

    @staticmethod
    def _un_coup_suffit(a):
        from .espace import BLINDAGE
        return BLINDAGE[a.adversaire] >= 2 * ECHELLE

    def _ou_tirer(self):
        """Ceux sur qui tirer une salve, dans l'ordre : la cible du bord, puis les plus pressants. Le capitaine a choisi ? Elle seule."""
        if not self.plusieurs or self.vise_a_la_main:
            return [self.vise]
        return [self.vise] + sorted((a for a in self.vifs if a is not self.vise), key=self._urgence)

    def _a_portee(self, portee):
        """Celui qu'une tourelle de cette portée peut viser : la cible du bord, sinon le plus proche ; à défaut, la cible du bord."""
        vus = [a for a in self.vifs if not a.piste_lui and self.nous.distance(a.eux) < portee]
        return self.vise if self.vise in vus or not vus else min(vus, key=lambda a: self.nous.distance(a.eux))

    def _le_plus_dangereux(self):
        """Celui dont on passera le plus près, compté en portées de ses armes : c'est de lui qu'il faut s'écarter."""
        from .espace import croisement
        if not self.plusieurs:
            return self.vise

        def marge(a):
            t, passe = croisement(self.nous, a.piste_lui or a.eux)
            return (not t, passe / max(self.arme_lui(x)["portee"] for x in a.montures_lui))
        return min(self.vifs, key=marge)

    def _repere(self):
        """Celui par rapport à qui l'on manœuvre."""
        return self._de_preference(next((a for a in self.vifs if a.id == self.cap.get("de")), None))

    # --- Les amener, les sortir ----------------------------------------------------------------------------
    def _amener(self, cles, armes):
        """Les autres adversaires. Un suiveur se tient près du premier ; un autre vaisseau arrive de son côté."""
        from .espace import DEPART, FICHES
        from .combat import ADVERSAIRES
        from .materiel import armer
        chef = self.adversaires[0]
        for n, cle in enumerate(cles, 1):
            if n >= len(LETTRES) or cle != "suiveur" and cle not in ADVERSAIRES:
                raise OrdreInvalide(f"Au plus {len(LETTRES)} adversaires, parmi : suiveur, " + ", ".join(ADVERSAIRES) + ".")
            a = Adversaire(n, chef if cle == "suiveur" else None)
            self.adversaires.append(a)
            with self._sur(a):
                self.adversaire, self.armes, self.renfort, self.controle, self.ennemi = cle, armes, 0, 0, ECHELLE
                self.lui = armer(SUIVEUR if cle == "suiveur" else ADVERSAIRES[cle], armes)
                angle, loin = radians(self._de("place") % 360), FORMATION[0] + self._de("ecart") % (FORMATION[1] - FORMATION[0])
                if a.suit:
                    lieu = Mobile(chef.eux.x + cos(angle) * loin, chef.eux.y + sin(angle) * loin, chef.eux.vx, chef.eux.vy)
                else:                                # il se présente à moins de 40 degrés du premier, à la même distance
                    x, y = chef.eux.x, chef.eux.y
                    biais = radians(10 + self._de("biais") % 30) * (1 if self._de("bord") % 2 else -1)
                    lieu = Mobile(x * cos(biais) - y * sin(biais), x * sin(biais) + y * cos(biais), chef.eux.vx * cos(biais), chef.eux.vx * sin(biais))
                self._dresser(FICHE_SUIVEUR if cle == "suiveur" else FICHES[cle], lieu)
                self._ouvrir_ses_yeux()
        self.vifs = list(self.adversaires)

    def _finir(self, issue, texte):
        """Un adversaire qui sort ne finit le combat que s'il était le dernier."""
        if issue in SORTIES and len(self.adversaires) > 1:
            return self._retirer(self._a, issue, texte)
        super()._finir(issue, texte)

    def _retirer(self, a, issue, texte):
        chef = self.adversaires[0]
        a.fin = issue
        self._noter(texte)
        obeissent = [x for x in self.vifs if x.suit is a and not x.fin] if issue != "detruit" else []
        for x in obeissent:
            x.fin = issue
        if obeissent:
            self._noter("Ceux qui le suivaient coupent leurs feux avec lui.")
        self.vifs = [x for x in self.vifs if not x.fin]
        if not self.vifs:
            self._designer(chef)
            self.fin = chef.fin
            return
        if issue in ("retourne", "treve"):           # il rappelle ce qu'il avait en vol
            self.salves = [s for s in self.salves if s.camp == "nous" or not s.adv or not s.adv.fin or s.adv.fin == "detruit"]
        if self.vise.fin:
            self.vise_a_la_main = False
            self._designer(min(self.vifs, key=self._urgence))
            self._noter(f"Cible désignée : le {self._nommer(self.vise)}.")
        self._reorienter([s for s in self.salves if s.camp == "nous" and s.adv and s.adv.fin])

    def _reorienter(self, salves, vers=None):
        """Nos salves privées de but en prennent un autre, si quelqu'un les guide encore. Leur élan, lui, ne change pas."""
        vers = vers or self.vise
        for s in salves:
            with self._sur(vers):
                if self._tenue(s):
                    s.adv, s.retour = vers, False
                    self._noter(f"Salve {s.id} : réorientée vers le {self._nommer(vers)}.")
                else:
                    self.salves.remove(s)
                    self._noter(f"Salve {s.id} : plus rien à viser, elle se détruit.")

    # --- Ils se parlent ---------------------------------------------------------------------------------------
    def _entendent(self):
        return [a for a in self.vifs if a.sourd < SOURD]

    def _se_prevenir(self):
        """À chaque regard : celui qui nous voit le dit aux autres."""
        lies = self._entendent()
        for a in lies:
            if a.piste_nous and any(not x.piste_nous and x.vu_nous == self.t for x in lies):
                with self._sur(a):
                    self._etre_vus()

    def _yeux_amis(self, sig, gene):
        """(vues, parallaxe) que lui apportent les autres adversaires qui l'entendent."""
        from objets import detection as D
        from objets.catalogue import OBJETS
        from .veille import BASE_UTILE
        moi, vues, parallaxe = self._a, [], 0.0
        if not self.plusieurs or moi.sourd >= SOURD:
            return vues, parallaxe
        ax, ay, _, _ = moi.eux.vers(self.nous)
        for a in self._entendent():
            if a is moi:
                continue
            with self._sur(a):
                eclaire, d = self._il_eclaire(), self.distance()
                siennes = [self._un_oeil(x, sig, d, a.vision_lui["sues"], gene, (ECHELLE - a.sourd) / ECHELLE) for x in a.vision_lui["yeux"] if eclaire or OBJETS[x].details["mode"] == "passif"]
            bx, by, _, _ = a.eux.vers(self.nous)
            angle = abs(ax * by - ay * bx) / ((hypot(ax, ay) * hypot(bx, by)) or 1)
            vues += siennes
            parallaxe = max(parallaxe, angle / BASE_UTILE * max((v[0] for v in siennes), default=0))
        return vues, parallaxe

    def restant(self):
        """Ce qui leur reste de moyens, sur 1000 : chacun compte pour ses tubes au départ."""
        return sum(len(a.tubes_lui) * a.ennemi * (not a.fin) for a in self.adversaires) // sum(len(a.tubes_lui) for a in self.adversaires)

    def _pression(self):
        """L'intrusion que nous subissons : le plus fort des pirates d'en face, et un quart de l'effort des autres."""
        if not self.plusieurs:
            return super()._pression()
        forces = sorted((a.lui["intrusion"] for a in self.vifs), reverse=True)
        return forces[0] + sum(forces[1:]) // 4

    def gene(self):
        if not self.plusieurs:
            return super().gene()
        r = 0
        for a in self.vifs:
            with self._sur(a):
                r = max(r, super().gene())
        return r

    # --- Le convoi --------------------------------------------------------------------------------------------
    def _former_convoi(self):
        """Serrés autour de nous quand nous volons au milieu d'eux, étirés sinon."""
        pas = RANG * (1 + 4 * self.couverture / ECHELLE)
        self.convoi = [Cargo(f"C{i + 1}", self.nous, -pas * (1 + i // 2), pas * (1 if i % 2 else -1)) for i in range(self.cargos)]

    def _suivre_convoi(self):
        for c in self.convoi:
            c.avancer() if c.perdu else c.suivre(self.nous)

    def _choisir_but(self, s):
        """Une salve adverse vise le vaisseau, ou l'un de ceux que nous escortons."""
        restent = [c for c in self.convoi if not c.perdu]
        if restent and self._reussit(self.couverture, "convoi", s.id):
            s.but = restent[self._de("quel cargo", s.id) % len(restent)]

    def _frapper_cargo(self, s, vrais):
        if s.but.perdu or not any(self._reussit(600, "coule", s.id, i) for i in range(len(vrais))):
            return self._noter(f"Salve {s.id} : {len(vrais)} sur le cargo {s.but.id}, il tient.")
        s.but.perdu = True
        self.cargos -= 1
        self._noter(f"Un cargo est perdu, il en reste {self.cargos}.")

    # --- Ce que le capitaine en voit --------------------------------------------------------------------------
    def vue_adverses(self):
        from .espace import croisement
        r = []
        for a in self.adversaires:
            with self._sur(a):
                lui = self.cible()
                t, passe = croisement(self.nous, lui)
                r.append({"id": a.id, "nom": self._nommer(a), "x": lui.x, "y": lui.y, "vx": lui.vx, "vy": lui.vy, "flou": self.flou_lui(), "perdu": bool(a.piste_lui) and not a.fin,
                          "etat": self._etat_lui() if not a.piste_lui or a.fin else "perdu de vue", "distance": round(self.nous.distance(lui)), "croisement": {"dans": round(t), "distance": round(passe)},
                          "vise": a is self.vise, "solution": a.solution, "controle": a.controle, "suit": a.suit and a.suit.id, "fin": a.fin,
                          "portee": max((self.arme_lui(x)["portee"] for x in a.montures_lui), default=None) if self.mesures()["niveau"] > 1 else None})
        return r

    def vue_convoi(self):
        return [{"id": c.id, "x": c.x, "y": c.y, "distance": round(self.nous.distance(c)), "perdu": c.perdu} for c in self.convoi]


for _nom in CHAMPS:
    setattr(Adversaires, _nom, _champ(_nom))

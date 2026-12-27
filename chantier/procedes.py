"""Les façons de pousser montées sur ce vaisseau : quel procédé dans chaque moteur, de quelle taille, et ce que cela change à ses pièces.

Les tuiles d'un même type forment un seul moteur : c'est leur masse ensemble qui décide s'il marche, et ce qu'il donne par tonne.
Le résultat s'ajoute à « vaisseau.effets », comme une technologie : le chantier, le calcul de vol et le bord en volume le lisent sans rien savoir d'ici.
La physique est dans modeles_moteurs.py, ses sources dans docs/moteurs.md.
"""
from math import ceil

from technologies.catalogue import TECHNOS

from . import contenu as C
from . import modeles_moteurs as MM
from .vaisseau import Interdit

JOURS = 2          # à quai, pour changer de procédé une fois l'équipement installé
MESURES = ("ejection", "duree", "allumage")


def masse(tuile):
    """Tonnes d'une pièce de série. L'alléger ne lui retire pas de puissance."""
    return C.masse_de_serie(tuile)


def monte(v, tuile):
    p = MM.PROCEDES[tuile]
    return p.get(v.procedes.get(tuile)) or MM.defaut(tuile)


def nombre(v, tuile):
    return sum(1 for _, t in v.tuiles() if t["type"] == tuile)


def regimes(v, tuile):
    """Les régimes du moteur entier que forment ces tuiles. Vide : trop petit pour marcher."""
    n = nombre(v, tuile)
    return MM.regimes(tuile, monte(v, tuile).id, round(n * masse(tuile), 6)) if n else ()


def pieces_mini(p):
    """Combien de pièces il faut pour qu'un procédé marche."""
    return max(1, ceil(p.mini() / masse(p.tuile) - 1e-6))


def debit(v, tuile):
    """Combien de fois sa poussée ce moteur sait donner en jetant plus d'ergols moins vite. Un procédé changé suit son modèle."""
    if monte(v, tuile) is MM.defaut(tuile):
        return C.TUILES[tuile].get("debit", 1)
    r = [x for x in regimes(v, tuile) if x.carburant is None and x.ejection]
    return max(1.0, max((x.poussee for x in r), default=0) / r[0].poussee) if r else 1


def appliquer(v, effets):
    """Ajoute aux effets des technologies ce que changent le procédé et la taille de chaque moteur. Les pourcentages s'additionnent :
    on calcule celui qui donne le bon produit."""
    r = dict(effets)
    for tuile in sorted({t["type"] for _, t in v.tuiles()} & set(MM.PROCEDES)):
        p, siens = monte(v, tuile), regimes(v, tuile)
        serie, kn = MM.fiche(tuile, masse(tuile))      # ce que la fiche suppose : on n'y ajoute que l'écart
        rapports = {k: getattr(siens[0], k) / getattr(serie, k) for k in MESURES if siens and getattr(serie, k)}
        rapports["poussee"] = siens[0].poussee / nombre(v, tuile) / kn if siens else 0.0
        for champ, rapport in rapports.items():
            base = 1 + (effets.get(champ, 0) + effets.get(f"{tuile}.{champ}", 0)) / 100
            ecart = 100 * base * (rapport - 1)
            if abs(ecart) > 0.05:
                r[f"{tuile}.{champ}"] = r.get(f"{tuile}.{champ}", 0) + ecart
        for champ, n in p.autres.items():
            r[f"{tuile}.{champ}"] = r.get(f"{tuile}.{champ}", 0) + n
    return r


def trop_petit(v, types):
    """« trop petit : il faut 3 pièces, il y en a 1 », ou None."""
    for t in sorted(set(types) & set(MM.PROCEDES)):
        if nombre(v, t) and not regimes(v, t):
            return f"trop petit pour marcher : il faut {pieces_mini(monte(v, t))} pièces, il y en a {nombre(v, t)}"
    return None


def regimes_du_bord(c, types, x):
    """Les régimes des moteurs de ces types, tels que ce bord les tient : technologies, équipe, énergie et usure comprises.
    Le premier est celui que donnent « poussee » et « ejection » dans x, voir propulsions.caracteristiques."""
    v, r = c.vaisseau, []
    types = sorted(set(types) & set(MM.PROCEDES), key=lambda t: -(regimes(v, t)[0].poussee if regimes(v, t) else 0))
    tous = [(t, regimes(v, t)) for t in types if regimes(v, t)]
    if not tous or not x["poussee"]:
        return r
    base = sum(rs[0].poussee for _, rs in tous)
    pleins = v.carburants()
    for i, premier in enumerate(tous[0][1]):
        # Avec deux sortes de moteurs ensemble, chacun prend son régime du même rang, ou garde son dernier.
        ensemble = [rs[min(i, len(rs) - 1)] for _, rs in tous]
        carburant = premier.carburant or x["carburant"]
        jet = x["ejection"] / tous[0][1][0].ejection if premier.ejection and len(tous) == 1 else 1
        debits = sum(e.debit for e in ensemble)
        r.append({"nom": premier.nom, "poussee": x["poussee"] * sum(e.poussee for e in ensemble) / base,
                  "ejection": x["ejection"] if not i else sum(e.poussee for e in ensemble) / debits * jet if debits else 0.0,
                  "duree": x["duree"] if not i else min(e.duree for e in ensemble), "allumage": x["allumage"], "allumages": premier.allumages,
                  "carburant": carburant, "tonnes": pleins.get(carburant, 0.0) if carburant else 0.0, "source": premier.source, "impulsions": premier.impulsions,
                  "puissance": sum(e.puissance for e in ensemble), "chaleur": sum(e.chaleur for e in ensemble)})
    return r


# --- Changer de procédé ---------------------------------------------------------------------
def refus(c, p):
    """Pourquoi ce procédé ne peut pas être monté ici, ou None."""
    if not nombre(c.vaisseau, p.tuile):
        return f"aucune pièce à bord : {C.TUILES[p.tuile]['nom'].lower()}"
    if p.techno and p.techno not in c.bord.installees:
        return f"il faut installer : {TECHNOS[p.techno].nom.lower()} ({p.techno})"
    n = pieces_mini(p)
    if nombre(c.vaisseau, p.tuile) < n:
        return f"trop petit : il faut {n} pièces, il y en a {nombre(c.vaisseau, p.tuile)}"
    return None


def changer(c, tuile, id_):
    """Remonte tout le moteur sur un autre procédé, à quai."""
    from . import propulsions as PR
    c._a_quai()
    tuile = {t: t for t in MM.PROCEDES}.get(tuile) or next((t for k, x in PR.PROPULSIONS.items() if k == tuile for t in x["tuiles"] if t in MM.PROCEDES and nombre(c.vaisseau, t)), None)
    if not tuile or id_ not in MM.PROCEDES[tuile]:
        raise Interdit("Exemple : procede nucleaire cermet. Procédés : " + ("procedes." if not tuile else ", ".join(MM.PROCEDES[tuile]) + "."))
    p = MM.PROCEDES[tuile][id_]
    if monte(c.vaisseau, tuile) is p:
        raise Interdit("C'est déjà le procédé monté.")
    non = refus(c, p)
    if non:
        raise Interdit(non[0].upper() + non[1:] + ".")
    if not any(q["technique"] >= PR.TECHNIQUE and q["specialite"] == "machines" for q in c.equipage.values()):
        raise Interdit(f"Personne à bord ne sait le faire : il faut quelqu'un des machines à {PR.TECHNIQUE // 10} % sur un chantier.")
    c.vaisseau.procedes[tuile] = id_
    c._actualiser()
    c.noter(f"{C.TUILES[tuile]['nom']} : remonté sur le procédé « {p.nom.lower()} ».")
    if getattr(c, "bord3d", None) is not None:
        c.bord3d.appliquer_technologies(dict(c.vaisseau.effets))
    c.passer(JOURS)


# --- L'écran --------------------------------------------------------------------------------
def _n(x, chiffres=3):
    x = float(f"{x:.{chiffres}g}")
    return (f"{x:,.0f}".replace(",", " ") if x >= 100 or x == int(x) else f"{x:g}").replace(".", ",")


def _force(kn):
    return f"{_n(kn)} kN" if kn >= 1 else f"{_n(kn * 1000)} N"


def dire_regime(r):
    jet = f" à {_n(r.ejection)} km/s" if r.ejection and not r.nom.startswith("jet à") else ""
    coups = f", une charge de {_n(r.impulsions['kg'])} kg toutes les {_n(r.impulsions['secondes'])} s" if r.impulsions else ""
    return f"{r.nom} : {_force(r.poussee)}{jet}{coups}"


def ecran(c, quoi=None):
    """Sans mot : les procédés des moteurs du bord. Avec « tout » : toutes les façons de pousser que l'on sait écrire."""
    v = c.vaisseau
    lignes = ["UNE MÊME PIÈCE, PLUSIEURS FAÇONS DE POUSSER. Changer, deux jours à quai : procede MOTEUR NOM."]
    for tuile, siens in MM.PROCEDES.items():
        n = nombre(v, tuile)
        if not n and quoi != "tout" and quoi != tuile:
            continue
        total = max(1, n)
        lignes.append(f"{C.TUILES[tuile]['nom']} ({tuile}), " + (f"{n} pièce{'s' * (n > 1)}, {_n(n * masse(tuile))} t :" if n else "pour une taille de référence :"))
        for p in siens.values():
            taille = total if n else max(MM.REFERENCE.get(tuile, 1), pieces_mini(p))
            rs = MM.regimes(tuile, p.id, round(taille * masse(tuile), 6))
            non = refus(c, p) if n else (f"il faut installer : {TECHNOS[p.techno].nom.lower()} ({p.techno})" if p.techno else None)
            lignes.append(f" {'>' if n and monte(v, tuile) is p else ' '} {p.id:22} {p.nom}. {p.texte} [{p.appui}]")
            lignes += [f"      {dire_regime(r)}" for r in rs] if rs else []
            if non:
                lignes.append(f"      {non}")
    if len(lignes) == 1:
        lignes.append("Aucun moteur à bord n'en a. Tout voir : procedes tout.")
    return "\n".join(lignes)


def tableau():
    """Le tableau de docs/moteurs.md, calculé. `python3 -m chantier.procedes` l'écrit ; un essai vérifie que le document le suit."""
    lignes = ["| Pièce | Façon de pousser | Pièces | Régimes | Appui | Technologie |", "|---|---|---|---|---|---|"]
    for tuile, tous in MM.PROCEDES.items():
        for p in tous.values():
            mini = pieces_mini(p)
            n = max(MM.REFERENCE.get(tuile, 1), mini)
            vus = "<br>".join(_force(r.poussee) + (f" à {_n(r.ejection)} km/s" if r.ejection else "") for r in p.regimes(n * masse(tuile)))
            lignes.append(f"| {C.TUILES[tuile]['nom']} | {p.nom} | {n}{f' (au moins {mini})' if mini > 1 else ''} | {vus} | {p.appui} | {f'`{p.techno}`' if p.techno else 'au départ'} |")
    return "\n".join(lignes)


if __name__ == "__main__":
    print(tableau())

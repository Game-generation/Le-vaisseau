"""Où sont vraiment les astres. Rien n'est inventé ici : les éléments viennent du JPL, et la date fait le reste.

Planètes : éléments moyens de Standish et Williams, valables de l'an -3000 à l'an 3000 (ssd.jpl.nasa.gov/planets/approx_pos.html, table 2a).
Petits astres : base des petits corps du JPL (ssd-api.jpl.nasa.gov/sbdb.api), orbite d'aujourd'hui prolongée jusqu'en 2156. Les planètes les
dérangent en chemin : la forme de l'orbite est juste, la place l'est à quelques dizaines de degrés près.
Un mois du jeu fait 30 jours, et l'année des astres fait ses vrais jours : le calendrier du jeu, avec ses années de 360 jours, avance
donc de cinq jours par an sur celui des astres. Les deux tombent ensemble le 1er octobre 2156, quand la partie commence.
"""
from functools import lru_cache
from math import cos, pi, radians, sin, sqrt

J2000, REPERE = 2451545.0, 2508797.0   # jours juliens : 1er janvier 2000 et 1er octobre 2156, à midi
MOIS_DU_REPERE = 141                    # le même jour, en mois depuis janvier 2145. Ne dépend pas de la date où la partie commence
AVANT = MOIS_DU_REPERE * 30             # jours
SIECLE, ANNEE = 36525.0, 360.0         # jours ; l'année du jeu en compte douze fois trente

# demi-grand axe (ua), excentricité, inclinaison, longitude moyenne, longitude du périhélie, longitude du nœud (degrés, le 1er janvier 2000) ;
# puis ce qui change par siècle : longitude moyenne, périhélie, nœud
PLANETES = {
    "mercure": (0.38709843, 0.20563661, 7.00559432, 252.25166724, 77.45771895, 48.33961819, 149472.67486623, 0.15940013, -0.12214182),
    "venus": (0.72332102, 0.00676399, 3.39777545, 181.97970850, 131.76755713, 76.67261496, 58517.81560260, 0.05679648, -0.27274174),
    "terre": (1.00000018, 0.01673163, 0.0, 100.46691572, 102.93005885, 0.0, 35999.37306329, 0.31795260, 0.0),
    "mars": (1.52371243, 0.09336511, 1.85181869, -4.56813164, -23.91744784, 49.71320984, 19140.29934243, 0.45223625, -0.26852431),
    "jupiter": (5.20248019, 0.04853590, 1.29861416, 34.33479152, 14.27495244, 100.29282654, 3034.90371757, 0.18199196, 0.13024619),
    "saturne": (9.54149883, 0.05550825, 2.49424102, 50.07571329, 92.86136063, 113.63998702, 1222.11494724, 0.54179478, -0.25015002),
    "uranus": (19.18797948, 0.04685740, 0.77298127, 314.20276625, 172.43404441, 73.96250215, 428.49512595, 0.09266985, 0.05739699),
    "neptune": (30.06952752, 0.00895439, 1.77005520, 304.22289287, 46.68158724, 131.78635853, 218.46515314, 0.01009938, -0.00606302),
    "pluton": (39.48686035, 0.24885238, 17.14104260, 238.96535011, 224.09702598, 110.30167986, 145.18042903, -0.00968827, -0.00809981),
}
# demi-grand axe, excentricité, inclinaison, nœud, argument du périhélie, anomalie moyenne (degrés), jour julien de l'anomalie
PETITS = {
    "ceres": (2.766, 0.0797, 10.6, 80.2, 73.3, 274, 2461200.5), "pallas": (2.770, 0.231, 34.9, 173, 311, 254, 2461200.5), "junon": (2.671, 0.256, 13.0, 170, 248, 263, 2461200.5),
    "vesta": (2.361, 0.0902, 7.14, 104, 151, 81.2, 2461200.5), "hygie": (3.149, 0.107, 3.83, 283, 312, 252, 2461200.5), "psyche": (2.923, 0.135, 3.1, 150, 230, 79.8, 2461200.5),
    "interamnia": (3.06, 0.155, 17.3, 280, 94.1, 221, 2461200.5), "eros": (1.458, 0.223, 10.8, 304, 179, 62.5, 2461200.5), "hector": (5.28, 0.0243, 18.1, 343, 181, 24.9, 2461200.5), "patrocle": (5.21, 0.139, 22.1, 44.3, 309, 58.7, 2461200.5),
    "chariklo": (15.7, 0.171, 23.4, 300, 241, 130, 2461200.5), "chiron": (13.7, 0.38, 6.93, 209, 339, 217, 2461200.5), "orcus": (39.4, 0.221, 20.6, 268, 73.6, 189, 2461200.5),
    "haumea": (43.1, 0.194, 28.2, 122, 241, 223, 2461200.5), "quaoar": (43.2, 0.0352, 7.99, 189, 163, 293, 2461200.5), "makemake": (45.6, 0.159, 29.0, 79.3, 297, 170, 2461200.5),
    "gonggong": (66.9, 0.504, 30.9, 337, 207, 112, 2461200.5), "eris": (67.9, 0.438, 43.9, 36, 151, 212, 2461200.5), "sedna": (544, 0.86, 11.9, 145, 311, 359, 2461200.5),
    "arrokoth": (44.1, 0.0356, 2.45, 159, 189, 311, 2461200.5),
    "halley": (17.9, 0.968, 162, 59.1, 112, 0, 2446469.974),   # au plus près du Soleil en février 1986
}
LUNE = (218.3165, 13.17639648)   # longitude moyenne le 1er janvier 2000, degrés par jour


def _planete(a, e, i, l0, p0, n0, dl, dp, dn):
    t = (REPERE - J2000) / SIECLE
    longitude, perihelie, noeud, jours = l0 + dl * t, p0 + dp * t, n0 + dn * t, 360 * SIECLE / (dl - dp)
    return a, e, i, noeud, perihelie, longitude - perihelie, jours


def _petit(a, e, i, noeud, w, m, quand):
    jours = 365.2569 * a ** 1.5
    return a, e, i, noeud, noeud + w, m + 360 * (REPERE - quand) / jours, jours


def _orbite(a, e, i, noeud, perihelie, m, jours):
    """{a, e, i, noeud, angle} en ua et radians, periode en années du jeu, phase en tours au premier mois de la simulation."""
    return {"a": a, "e": e, "i": radians(i), "noeud": radians(noeud % 360), "angle": radians(perihelie % 360), "periode": jours / ANNEE, "phase": (m / 360 - AVANT / jours) % 1}


ORBITES = {**{k: _orbite(*_planete(*x)) for k, x in PLANETES.items()}, **{k: _orbite(*_petit(*x)) for k, x in PETITS.items()}}
PHASE_LUNE = ((LUNE[0] + LUNE[1] * (REPERE - J2000 - AVANT)) / 360) % 1


def mois(jour_julien):
    """La date du jeu où les astres sont à leur place de ce jour-là."""
    return MOIS_DU_REPERE + (jour_julien - REPERE) / 30


def kepler(m, e):
    """L'anomalie excentrique : où en est l'astre sur une orbite allongée, plus lent quand il est loin."""
    m = (m + pi) % (2 * pi) - pi
    x = m if e < 0.8 else pi if m >= 0 else -pi
    for _ in range(30):
        pas = (x - e * sin(x) - m) / (1 - e * cos(x))
        x -= pas
        if abs(pas) < 1e-10:
            break
    return x


def incliner(x, y, i, noeud):
    """Un point (x, y) du plan de son orbite, remis dans l'espace : plan de l'orbite terrestre, z vers le nord. Angles en radians."""
    c, s = cos(noeud), sin(noeud)
    u, v = x * c + y * s, y * c - x * s  # depuis la ligne où les deux plans se croisent
    return u * c - v * cos(i) * s, u * s + v * cos(i) * c, v * sin(i)


def sur_orbite(a, e, angle, periode, phase, i, noeud, mois):
    """(x, y, z) d'un astre à une date, en mois depuis le début de la simulation."""
    m = 2 * pi * (phase + mois / 12 / periode)
    if not e:
        return incliner(a * cos(m), a * sin(m), i, noeud)
    x = kepler(m, e)
    u, v = a * (cos(x) - e), a * sqrt(1 - e * e) * sin(x)
    return incliner(u * cos(angle) - v * sin(angle), u * sin(angle) + v * cos(angle), i, noeud)


@lru_cache(maxsize=8192)
def place(id_, mois):
    """(x, y, z) d'un astre connu, le Soleil en (0, 0, 0)."""
    o = ORBITES[id_]
    return sur_orbite(o["a"], o["e"], o["angle"], o["periode"], o["phase"], o["i"], o["noeud"], mois)

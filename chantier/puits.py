"""Quitter une planète, ou s'y arrêter : ce que son attraction coûte, et ce qu'elle fait gagner.

Le port tourne haut autour de la planète. Un moteur faible s'en éloigne en spirale et paie toute la vitesse de cette orbite.
Un moteur fort a deux autres façons de faire : pousser d'un coup depuis le port, ou d'abord tomber vers la planète et pousser
au plus bas, là où le vaisseau va le plus vite. La même poussée y donne bien plus d'énergie (effet Oberth).
À l'arrivée, les mêmes manœuvres se font à l'envers, au même prix. Longueurs en m, temps en s.
"""

from collections import namedtuple
from math import asin, ceil, cos, inf, pi, sin, sqrt

from .spatial3d import add, cross, mul, norme, unit

# Constante de gravitation (m³/s²), rayon, hauteur sûre la plus basse, rayon de l'orbite du port. Les deux premières sont
# celles des tables du JPL ; les ports hauts sont un choix du jeu, pour que les moteurs faibles puissent partir.
Astre = namedtuple("Astre", "mu rayon ras port")
ASTRES = {
    "Terre": Astre(3.986e14, 6.378e6, 3.0e5, 1.0e8),
    "Lune": Astre(3.986e14, 6.378e6, 3.0e5, 3.844e8),   # le port de la Lune tourne avec elle autour de la Terre
    "Vénus": Astre(3.249e14, 6.052e6, 3.0e5, 1.0e8),
    "Mars": Astre(4.283e13, 3.396e6, 2.0e5, 4.0e7),
}
BRUSQUE = 0.1   # une poussée est brève si elle dure moins que cette part d'un tour du port

Manoeuvre = namedtuple("Manoeuvre", "nom elan secondes passages")
RIEN = Manoeuvre("libre", 0.0, 0.0, 0)


def manoeuvres(astre, vitesse, acceleration):
    """Toutes les façons de quitter le port avec `vitesse` m/s de reste, une fois loin de la planète."""
    if astre is None:   # ni puits ni gain : un astéroïde
        return [RIEN._replace(elan=vitesse, secondes=vitesse / acceleration)]
    mu, bas, port = astre.mu, astre.rayon + astre.ras, astre.port
    tourne, tour = sqrt(mu / port), 2 * pi * sqrt(port ** 3 / mu)
    lent = tourne + vitesse
    r = [Manoeuvre("spirale", lent, lent / acceleration, 0)]
    direct = sqrt(vitesse ** 2 + 2 * tourne ** 2) - tourne
    if direct / acceleration <= BRUSQUE * tour:
        r.append(Manoeuvre("directe", direct, direct / acceleration, 0))
    # Tomber : freiner un peu au port, puis pousser au plus bas. Une longue poussée se partage en plusieurs passages.
    axe = (port + bas) / 2
    haut, vite = sqrt(mu * (2 / port - 1 / axe)), sqrt(mu * (2 / bas - 1 / axe))
    chute, pousse = tourne - haut, sqrt(vitesse ** 2 + 2 * mu / bas) - vite
    if chute / acceleration <= BRUSQUE * tour:
        passages = max(1, ceil(pousse / acceleration / (2 * bas / vite)))
        demi = pi * sqrt(axe ** 3 / mu)
        r.append(Manoeuvre("plongée", chute + pousse, chute / acceleration + demi * (2 * passages - 1), passages))
    return r


def meilleure(astre, vitesse, acceleration, temps=inf):
    """La manœuvre qui demande le moins d'élan sans prendre plus de `temps` secondes, ou None."""
    return min((x for x in manoeuvres(astre, vitesse, acceleration) if x.secondes <= temps), key=lambda x: x.elan, default=None)


# --- Voler une plongée -----------------------------------------------------------------------
# Du port, on tombe vers la planète, on pousse au plus bas, et l'on repart. À l'arrivée, tout se fait à l'envers. Au plus bas, le
# vaisseau va dans le sens inverse de celui qu'il avait au port : freiner en haut et accélérer en bas, c'est pousser du même côté.
# Le vaisseau garde donc un seul cap pendant toute la manœuvre.
PLONGE = {"Terre", "Vénus", "Mars"}   # pas la Lune : son port tourne avec elle, et ne passe au bon endroit que certains jours
AVANCE = 1200.0                       # s : on commence à prendre son cap un peu avant l'heure
HAUT = (0.0, 0.0, 1.0)                # on passe du même côté que les planètes tournent


def plonger(lieu, vitesse, acceleration):
    """La plongée qui quitte ce port avec `vitesse` m/s de reste, ou qui s'y arrête, si elle demande moins d'élan que sans planète."""
    if lieu not in PLONGE or vitesse <= 0:
        return None
    r = next((x for x in manoeuvres(ASTRES[lieu], vitesse, acceleration) if x.nom == "plongée"), None)
    return r if r and r.elan < 0.98 * vitesse else None


def _ellipse(astre):
    """(demi-axe, excentricité, tour en s, m/s à perdre au port pour tomber)."""
    bas, port = astre.rayon + astre.ras, astre.port
    axe = (port + bas) / 2
    return axe, (port - bas) / (port + bas), 2 * pi * sqrt(axe ** 3 / astre.mu), sqrt(astre.mu / port) - sqrt(astre.mu * (2 / port - 1 / axe))


def plus_longue(lieu, plongee, acceleration):
    """Secondes de la plus longue poussée d'affilée de cette plongée : celle qui fait tomber, ou l'un des passages au plus bas."""
    chute = _ellipse(ASTRES[lieu])[3]
    return max(chute, (plongee.elan - chute) / plongee.passages) / acceleration


def ouvrir(lieu, sens, vitesse, acceleration, debut):
    """Ce qu'il faut retenir d'une plongée en cours, ou None. sens : 1 pour partir, -1 pour arriver. vitesse : loin de la planète, par rapport à elle."""
    m = plonger(lieu, norme(vitesse), acceleration)
    return m and {"lieu": lieu, "sens": sens, "vitesse": list(vitesse), "elan": m.elan, "donne": 0.0, "passages": m.passages, "acceleration": acceleration, "debut": debut, "duree": m.secondes}


def cap(x):
    """Direction de toutes les poussées de cette plongée."""
    astre, v = ASTRES[x["lieu"]], norme(x["vitesse"])
    tourne = asin(1 / (1 + (astre.rayon + astre.ras) * v * v / astre.mu))   # la planète courbe la route de cet angle, avant et après le plus bas
    return mul(_vite(x, tourne), x["sens"])


def _vite(x, tourne):
    """Direction du vaisseau au plus bas."""
    u, angle = unit(tuple(x["vitesse"])), -tourne * x["sens"]
    n = unit(add(HAUT, mul(u, -sum(a * b for a, b in zip(HAUT, u)))))
    return add(mul(u, cos(angle)), mul(cross(n, u), sin(angle)))


def permis(x, passe):
    """(m/s que l'on doit avoir donnés à cette heure, secondes jusqu'à la prochaine poussée). passe : secondes depuis le début."""
    _, _, tour, chute = _ellipse(ASTRES[x["lieu"]])
    part, a = (x["elan"] - chute) / x["passages"], x["acceleration"]
    if x["sens"] > 0:
        heures = [(0.0, chute), *((chute / a + tour * (k + 0.5), part) for k in range(x["passages"]))]
    else:
        heures = [*((tour * k, part) for k in range(x["passages"])), (x["duree"], chute)]
    du, attente = 0.0, inf
    for h, elan in heures:
        ouvre = h - elan / a / 2 - AVANCE
        if passe >= ouvre:
            du += elan
        else:
            attente = min(attente, ouvre - passe)
    return du, attente


def finie(x, passe):
    return x["donne"] >= x["elan"] - 0.5 and (x["sens"] > 0 or passe >= x["duree"])


def plongee(x, passe):
    """(place, vitesse) par rapport à la planète, à cette heure de la plongée."""
    astre, v = ASTRES[x["lieu"]], norme(x["vitesse"])
    axe, e, tour, _ = _ellipse(astre)
    m = 2 * pi * ((passe - x["duree"]) if x["sens"] > 0 else passe) / tour   # 0 au plus bas
    u = m
    for _ in range(60):   # équation de Kepler ; l'ellipse est très allongée, on avance donc prudemment
        pas = (u - e * sin(u) - m) / (1 - e * cos(u))
        u -= max(-0.5, min(0.5, pas))
        if abs(pas) < 1e-12:
            break
    tourne = asin(1 / (1 + (astre.rayon + astre.ras) * v * v / astre.mu))
    avant = _vite(x, tourne)
    bas = unit(cross(avant, unit(add(HAUT, mul(avant, -sum(a * b for a, b in zip(HAUT, avant)))))))
    b, w = sqrt(1 - e * e), sqrt(astre.mu / axe) / (1 - e * cos(u))
    return (add(mul(bas, axe * (cos(u) - e)), mul(avant, axe * b * sin(u))), add(mul(bas, -w * sin(u)), mul(avant, w * b * cos(u))))


# --- De la Terre à la Lune -------------------------------------------------------------------
# On ne quitte pas la Terre pour aller à la Lune : on monte. Un moteur plus faible que l'attraction ne peut que tourner en
# élargissant son orbite, et chaque mètre par seconde donné le fait passer à une orbite un peu plus lente et plus haute.
FORT = 0.01      # m/s² : au-delà, le moteur l'emporte sur l'attraction et l'on vole presque droit
COUPLE = {"Terre", "Lune"}


def orbitale(lieu):
    """m/s, sur l'orbite du port."""
    return sqrt(ASTRES[lieu].mu / ASTRES[lieu].port)


def spirale(de, vers, acceleration):
    """m/s à donner pour passer d'un port à l'autre en tournant autour de la Terre, ou None si ce n'est pas ainsi que l'on y va."""
    return abs(orbitale(de) - orbitale(vers)) if {de, vers} == COUPLE and acceleration < FORT else None


def place(de, vers, reste, acceleration, terre, lune):
    """(place, vitesse) sur la spirale quand il reste `reste` m/s à donner. terre et lune : leur (place, vitesse) à cette heure."""
    mu, fin = ASTRES["Terre"].mu, orbitale(vers)
    v = fin + reste if orbitale(de) > fin else fin - reste
    loin = tuple(a - b for a, b in zip(lune[0], terre[0]))
    x = unit(loin)
    y = unit(cross(cross(x, tuple(a - b for a, b in zip(lune[1], terre[1]))), x))
    # L'angle qu'il reste à tourner, moins celui dont la Lune avance : on finit à côté d'elle.
    tour = abs(v ** 4 - fin ** 4) / (4 * mu * acceleration) - orbitale("Lune") ** 3 / mu * reste / acceleration
    c, s = cos(-tour), sin(-tour)
    vers_ou, avant = add(mul(x, c), mul(y, s)), add(mul(x, -s), mul(y, c))
    return add(tuple(terre[0]), mul(vers_ou, mu / v ** 2)), add(tuple(terre[1]), mul(avant, v))

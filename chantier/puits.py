"""Quitter une planète, ou s'y arrêter : ce que son attraction coûte, et ce qu'elle fait gagner.

Le port tourne haut autour de la planète. Un moteur faible s'en éloigne en spirale et paie toute la vitesse de cette orbite.
Un moteur fort a deux autres façons de faire : pousser d'un coup depuis le port, ou d'abord tomber vers la planète et pousser
au plus bas, là où le vaisseau va le plus vite. La même poussée y donne bien plus d'énergie (effet Oberth).
À l'arrivée, les mêmes manœuvres se font à l'envers, au même prix. Longueurs en m, temps en s.
"""

from collections import namedtuple
from math import ceil, cos, inf, pi, sin, sqrt

from .spatial3d import add, cross, mul, unit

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

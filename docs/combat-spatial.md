# Combat spatial : capteurs, suivi, contre-mesures, élan

Code : `vaisseau/veille.py` (les appareils et la solution de tir), `vaisseau/regards.py` (le contact perdu, les leurres), `vaisseau/espace.py` (la bataille), `vaisseau/combat3d.py` (le lien avec la coque). `vaisseau/escadrille.py` (les groupes de drones). Essais : `tests/test_veille.py`, `tests/test_groupes.py`.

## Les appareils

- **Un passif écoute** : chaleur, reflet, émissions, sillage. Il ne donne qu'une direction. **Un actif éclaire** : il donne aussi la distance, et l'autre l'entend.
- **Au départ** : un œil infrarouge (4 kW), une lunette (3 kW), un radar (60 kW). Les suivants viennent avec les technologies (`objets/donnees/07_detection.txt`).
- **Quelqu'un les lit.** Sans personne, un appareil atteint 75 % de sa portée ; un bon lecteur la porte à 125 %. Une personne en lit deux sans se disperser, une IA de bord les lit tous tant qu'elle répond. Le veilleur se fatigue.
- **Le courant.** Tout ce qu'un passif consomme devient de la chaleur à bord ; la moitié pour un émetteur, le reste part par l'antenne. Si le réacteur tombe, il reste une batterie de 40 kWh. Elle nourrit les passifs des heures, le radar environ une demi-heure.
- **Un coup au but** peut emporter un appareil. Dans la coque, il tient à la machine qui le porte : détruite, elle l'emporte.
- **Ce que nous montrons** vient des moteurs réels : poussée fois éjection, divisé par deux, donne la puissance du jet. Un propulseur ionique se voit de bien moins loin qu'un moteur chimique.

## La solution de tir

Ce que nos appareils savent de lui, de 0 à 100 %. Elle multiplie la chance de nos missiles et de nos tourelles, de 0,8 à 1,2.

Des passifs seuls plafonnent à 65 %. Pour aller plus haut, il faut la distance : un radar, ou des drones qui regardent d'ailleurs. Des drones en éclairage la mesurent donc sans que le vaisseau émette, s'ils portent un détecteur et si la liaison tient. Un missile qui n'est plus guidé perd ce bénéfice. L'adversaire suit les mêmes règles.

Le **suivi des armes** partage les mêmes canaux : pour nos missiles, contre les siens, ou à parts égales.

## Les contre-mesures

| Moyen | Contre quoi | Ce qu'il coûte |
|---|---|---|
| Feux | têtes qui suivent la chaleur | un leurre ; 40 secondes, mais 1,7 fois plus fort |
| Paillettes | têtes radar | un leurre ; 40 secondes, mais 1,7 fois plus fort |
| Leurre complet | les deux | un leurre ; de 90 à 420 secondes selon les technologies |
| Sosie | l'adversaire et ses missiles | un tube, un vrai missile, 15 minutes |
| Drone en leurre | un missile qui arrive | souvent le drone |
| Bruit | ses radars, de loin | 90 kW, et on nous entend de très loin |
| Têtes chercheuses | ses missiles en approche | 60 kW |
| Faux échos | sa solution de tir | 40 kW |

- **Le bruit se perce de près.** L'écho gagne sur le bruit quand la distance baisse : à 3 000 km, il n'en reste que la moitié.
- **Un sosie ne vaut que par notre silence.** Il imite un vaisseau froid. Pousser nous trahit, éclairer ou tirer dit lequel est le vrai.

## L'élan des armes

- **Missile.** La moitié de ses dégâts vient de sa charge, l'autre de sa masse et du carré de sa vitesse d'arrivée. La référence est de 300 kg à 45 km/s ; le plafond est le double. Une charge nucléaire ne dépend pas de l'élan.
- **Obus.** Sa vitesse s'ajoute à celle à laquelle la cible vient à sa rencontre. Un canon frappe donc plus fort en se croisant qu'en poursuivant. Un laser n'y gagne rien.

## Les groupes de drones

Jusqu'à quatre groupes, A à D. Chacun a sa mission, sa place, son élan et vole au rythme de son propre plus lent : un éclaireur n'attend plus une brute.

- **Séparer** est possible partout : le nouveau groupe part de la même place, avec le même élan. **Réunir** demande d'être au hangar, ou à moins de 50 km et de 0,5 km/s l'un de l'autre.
- **Chaque règle ne compte que les drones de sa mission.** Ceux en attaque occupent sa défense, ceux en brouillage détournent ses missiles, ceux en interception visent la salve la plus proche d'eux.
- **Les éclaireurs s'écartent de l'axe**, de 20 % de la distance : vu d'ailleurs, l'ennemi se mesure mieux. Deux groupes d'éclaireurs prennent chacun un côté.
- **L'officier des drones, ou l'IA, sépare de lui-même** : d'un côté ceux qui n'ont que des yeux, de l'autre les armés. À partir de quatre drones, la moitié escorte et l'autre frappe. Si vous répartissez vous-même, il garde vos groupes et ne propose plus que des missions.
- **Liaison coupée**, tous les groupes sortis suivent la conduite réglée d'avance. Un intrus prend les drones de série un groupe à la fois, le plus proche de lui.
- **La réserve paie trois fois** : partir, s'arrêter, rentrer. Dans la carrière, un groupe ne prend donc pas plus du tiers de sa réserve en vitesse, puis se laisse porter. Il rentre de lui-même quand il lui reste juste de quoi s'arrêter et revenir en un quart d'heure. Avant, il brûlait tout en moins d'une minute et dérivait, perdu.

Ce que cela change, sur 24 batailles par cas : contre un chasseur, 1,3 drone de série sur 4 revient, contre aucun avant ; avec deux éclaireurs et deux drones armés, 4,0 sur 4 contre 3,3. Les victoires ne bougent pas de plus de deux batailles.

## Ce que cela coûte au calcul

Bataille pure, douze parties, huit drones, douze tubes, jusqu'à 117 missiles en vol : 0,121 ms par seconde simulée, contre 0,114 ms avant. Le tableau envoyé à la page prend 0,54 ms, contre 0,49 ms. Les groupes de drones y ajoutent environ 3 %.

## Ce qui manque

- L'adversaire « groupe de drones » vole encore d'un bloc : seuls nos drones se séparent.
- Un drone construit n'a que 1 à 7 km/s de réserve. Dans la carrière, il agit à quelques centaines de km du bord : il escorte, regarde de côté, ou frappe un ennemi qui passe tout près. Il ne va pas chercher un vaisseau à 20 000 km.
- Une bataille oppose un vaisseau à un adversaire, avec ses renforts comptés comme des tubes en plus.
- Les armes ne tirent pas encore sur la batterie : seuls les capteurs en dépendent.
- Les chiffres (veilleur, solution, brouillage) sont des choix d'équilibre, pas des mesures.

# Comment pousse chaque moteur

21 moteurs, 54 façons de pousser. Aucune poussée n'est écrite à la main : elle sort d'un modèle physique (`chantier/modeles_moteurs.py`) à partir de la masse installée. Aucun moteur n'est favorisé : le même calcul de vol les juge tous.

En jeu :

- `procedes` : les façons de pousser des moteurs du bord ; `procedes tout` : toutes ;
- `procede nucleaire particules` : remonter un moteur autrement. Il faut avoir installé la technologie, être à quai, avoir un bon mécanicien, et deux jours.

## Ce qui limite chaque famille

| Famille | D'où vient l'énergie | Ce qui la limite | Quand le moteur grandit |
|---|---|---|---|
| Chimique | le carburant lui-même | l'énergie par kilo : jet = √(2 × rendement × énergie) | rien ne change, on en met plus |
| Thermique | un cœur de fission qui chauffe de l'hydrogène | la température que le cœur supporte | mieux : la masse critique et l'écran pèsent moins en proportion |
| Électrique | le réacteur du bord | le courant, et ce que coûte chaque ion | rien ne change, on en met plus |
| Fusion | le plasma | les watts par kilo, dont une part sert à tenir le plasma | mieux : cette part diminue |
| Fragments de fission | les éclats eux-mêmes | la masse critique : en dessous, il ne marche pas | beaucoup mieux |
| Explosions | des charges jetées derrière | ce que la plaque encaisse | mieux : une plaque large attrape plus de plasma |
| Voiles et faisceaux | le Soleil ou un émetteur | poussée = puissance ÷ vitesse du faisceau, deux fois | une voile solaire, oui ; dans un faisceau, non, elle partage la même lumière |

Une règle vaut pour tous : **puissance du jet = poussée × vitesse du jet ÷ 2**. À puissance égale, pousser deux fois plus fort veut dire jeter deux fois moins vite, donc brûler quatre fois plus par seconde.

## Les régimes

Un régime est une façon de se servir du même moteur, sans rien démonter.

- **Les électriques** ralentissent leur jet pour pousser plus. Chaque ion coûte la même énergie à fabriquer, qu'il parte vite ou lentement : le rendement baisse donc avec la vitesse. Un moteur ionique qui passe de 50 à 25 km/s ne pousse que 1,5 fois plus fort, pas deux.
- **La fusion** mêle plus ou moins d'ergol au plasma. Elle garde presque toute sa puissance.
- **Le cœur chauffé** n'a qu'un régime : sa vitesse de jet ne dépend que de sa température.

## Les moteurs mixtes

| Moteur | Fort | Sobre |
|---|---|---|
| Oxygène dans la tuyère nucléaire | 2,7 fois la poussée, jet plus lent d'un tiers | l'hydrogène seul |
| Cœur à deux usages | le cœur chauffe l'hydrogène | le même cœur fait du courant, des arcs jettent l'hydrogène presque deux fois plus vite |
| Hydrogène dans les éclats de fission | cent fois la poussée | les éclats seuls, à 5 170 km/s |
| Injection dans le plasma | jusqu'à 19 fois la poussée | le plasma presque pur |

On peut aussi monter deux moteurs différents : l'un en appoint, l'autre pour la route (voir [les moteurs](propulsions.md)).

## Une explosion ou des milliers ?

Des milliers. Le plateau reçoit une charge toutes les 0,86 seconde : environ 4 200 par heure de poussée. Pour chacune, la plaque recule et les amortisseurs lissent le choc. La variante « serrée par le champ » utilise des charges douze fois plus faibles, et la voile à explosions une charge toutes les cinq secondes, devant le vaisseau.

## La taille

| Moteur | Petit | Grand |
|---|---|---|
| Cœur de graphite | 114 kW par kilo, seul | 180 kW par kilo, à dix |
| Fragments de fission | rien sous trois pièces | 670 W par kilo à cinq pièces, 1 380 à vingt |
| Cœur gazeux | rien sous quatre pièces | il faut une cavité de plusieurs mètres |
| Ionique | 103 W par kilo de propulseur | pareil |

Quand un moteur est trop petit, `moteurs` le dit et donne le nombre de pièces qu'il faut.

## Toutes les façons de pousser

Les poussées valent pour le nombre de pièces indiqué, sans technologie d'amélioration, à la distance de la Terre pour les voiles. Le premier régime est celui de la fiche. La colonne « appui » dit d'où viennent les nombres :

- **mesuré** : un moteur a tourné, au sol ou dans l'espace, avec ce jet et ce rendement. Sa version de 2155 est plus grosse ;
- **étude** : un projet chiffré et publié, jamais construit ;
- **hypothèse** : la physique est connue, mais un des nombres (souvent les watts par kilo) est choisi pour le jeu.

| Pièce | Façon de pousser | Pièces | Régimes | Appui | Technologie |
|---|---|---|---|---|---|
| Moteur chimique | Méthane et oxygène | 1 | 2 500 kN à 3,7 km/s | mesuré | au départ |
| Moteur chimique | Détonation tournante | 1 | 2 500 kN à 3,85 km/s | étude | `detonation_rotative` |
| Moteur chimique | Trois ergols | 1 | 1 960 kN à 5,3 km/s | mesuré | `trois_ergols` |
| Moteur chimique | Hydrogène métallique | 1 | 2 500 kN à 9,64 km/s | hypothèse | `hydrogene_metallique` |
| Propulseurs à poudre | Poudre | 1 | 999 kN à 2,9 km/s | mesuré | au départ |
| Propulseurs à poudre | Bloc et oxygène liquide | 1 | 444 kN à 3,26 km/s | mesuré | `propulsion_hybride` |
| Propulseurs à poudre | Aluminium et glace | 1 | 740 kN à 2,25 km/s | hypothèse | `aluminium_glace` |
| Moteur nucléaire thermique | Cœur de graphite | 1 | 257 kN à 8,46 km/s | mesuré | au départ |
| Moteur nucléaire thermique | Cœur de tungstène et céramique | 1 | 250 kN à 8,65 km/s | étude | `coeur_cermet` |
| Moteur nucléaire thermique | Cœur de carbures mêlés | 1 | 223 kN à 9,6 km/s | hypothèse | `coeur_carbure` |
| Moteur nucléaire thermique | Lit de particules | 1 | 559 kN à 9,86 km/s | étude | `coeur_particules` |
| Moteur nucléaire thermique | Oxygène dans la tuyère | 1 | 257 kN à 8,46 km/s<br>399 kN à 6,57 km/s<br>700 kN à 5,76 km/s | étude | `postcombustion_nucleaire` |
| Moteur nucléaire thermique | Cœur à deux usages | 1 | 229 kN à 8,46 km/s<br>13,3 N à 15 km/s | étude | `reacteur_deux_usages` |
| Moteur nucléaire thermique | Cœur liquide | 1 | 68,4 kN à 16,5 km/s | hypothèse | `coeur_liquide` |
| Moteur nucléaire thermique | Ampoule nucléaire | 2 (au moins 2) | 56,6 kN à 24,4 km/s | hypothèse | `ampoule_nucleaire` |
| Moteur nucléaire thermique | Cœur gazeux ouvert | 4 (au moins 4) | 34,9 kN à 33,7 km/s | étude | `coeur_gazeux` |
| Moteurs ioniques | Grilles au xénon | 1 | 24 N à 50 km/s<br>30,9 N à 35 km/s<br>36,4 N à 25 km/s | mesuré | au départ |
| Moteurs ioniques | Grandes grilles à deux étages | 1 | 8,82 N à 150 km/s<br>13 N à 100 km/s<br>24 N à 50 km/s | étude | `grilles_larges` |
| Moteurs ioniques | Pointes de métal liquide | 1 | 9,53 N à 100 km/s | mesuré | `emission_champ` |
| Moteurs à effet Hall | Xénon | 1 | 38,9 N à 28 km/s<br>46,8 N à 20 km/s | mesuré | au départ |
| Moteurs à effet Hall | Krypton et argon | 1 | 27,9 N à 35 km/s<br>33 N à 25 km/s | mesuré | `gaz_communs` |
| Moteurs à effet Hall | Ondes hélicon | 1 | 11,3 N à 30 km/s | étude | `helicon` |
| Moteur à magnétoplasma | Arc et champ magnétique | 1 | 52,6 N à 100 km/s<br>81,1 N à 60 km/s<br>120 N à 30 km/s | étude | au départ |
| Moteur à magnétoplasma | Plasma chauffé par ondes | 1 | 45,5 N à 120 km/s<br>18,4 N à 300 km/s<br>102 N à 50 km/s<br>178 N à 20 km/s | mesuré | `plasma_ondes` |
| Moteur à magnétoplasma | Induction pulsée | 1 | 54,9 N à 60 km/s<br>41,5 N à 100 km/s | mesuré | `induction_pulsee` |
| Moteur à magnétoplasma | Arc dans l'hélium | 1 | 164 N à 12 km/s | mesuré | `electrothermique` |
| Moteur à fusion | Anneau de plasma | 1 | 660 N à 350 km/s<br>1,28 kN à 180 km/s<br>2,57 kN à 90 km/s | étude | au départ |
| Moteur à fusion | Plasma qui se tient lui-même | 1 | 182 N à 100 km/s<br>364 N à 50 km/s | étude | `plasma_inverse` |
| Moteur à fusion | Colonne étranglée | 1 | 513 N à 500 km/s<br>1,28 kN à 200 km/s<br>3,21 kN à 80 km/s | hypothèse | `striction_magnetique` |
| Moteur à fusion | Proton et bore | 1 | 105 N à 980 km/s<br>294 N à 350 km/s<br>685 N à 150 km/s | hypothèse | `moteur_p_bore` |
| Moteur à plasma dense | Plasma dense | 1 | 1,1 kN à 280 km/s<br>2,2 kN à 140 km/s | hypothèse | au départ |
| Moteur à plasma dense | Injection de masse | 1 | 1,02 kN à 280 km/s<br>2,86 kN à 100 km/s<br>7,14 kN à 40 km/s<br>19 kN à 15 km/s | hypothèse | `postcombustion_plasma` |
| Moteur à fusion pulsée | Billes et lasers | 1 | 4,3 kN à 175 km/s<br>8,35 kN à 90 km/s<br>16,7 kN à 45 km/s | hypothèse | au départ |
| Moteur à fusion pulsée | Manchon de métal | 1 | 1,87 kN à 50 km/s<br>3,12 kN à 30 km/s<br>5,85 kN à 16 km/s | étude | `fusion_manchon` |
| Moteur à fusion pulsée | Amorçage par antiprotons | 1 | 3,97 kN à 350 km/s<br>10,3 kN à 135 km/s | hypothèse | `microfission_antiprotons` |
| Moteur à fragments de fission | Poussière d'uranium | 8 (au moins 3) | 48,6 N à 5 170 km/s | étude | au départ |
| Moteur à fragments de fission | Hydrogène dans les éclats | 8 (au moins 3) | 48,6 N à 5 170 km/s<br>5,26 kN à 314 km/s | étude | `postcombustion_fragments` |
| Moteur à eau salée nucléaire | Sel à 20 % | 1 | 5 610 kN à 66 km/s | étude | au départ |
| Plateau à explosions | Plaque et amortisseurs | 4 (au moins 2) | 3 650 kN à 18,3 km/s | étude | au départ |
| Plateau à explosions | Explosions serrées par le champ | 4 (au moins 2) | 237 kN à 73,1 km/s | hypothèse | `mini_impulsions` |
| Plateau à explosions | Voile à explosions | 4 | 2 050 kN à 502 km/s | hypothèse | `meduse` |
| Voile à fragments de fission | Voile et uranium | 1 | 178 N à 73 km/s | étude | au départ |
| Voile solaire | Miroir mince | 1 | 4,74 N | mesuré | au départ |
| Voile solaire | Câbles chargés | 1 | 14,5 N | étude | `voile_electrique` |
| Voile solaire | Bulle de plasma | 1 | 36,3 N | hypothèse | `bulle_plasma` |
| Voile laser | Laser d'un port | 1 | 667 N | étude | au départ |
| Miroir à photons recyclés | Photons renvoyés | 1 | 40 kN | étude | au départ |
| Voile magnétique poussée | Faisceau de particules | 1 | 29,9 kN | hypothèse | au départ |
| Anneau à projectiles | Chapelet de projectiles | 1 | 40 kN | hypothèse | au départ |
| Ramasseur d'ergols | Piste d'ergols | 1 | 20 kN | hypothèse | au départ |
| Moteur à antimatière | Plasma chauffé | 1 | 5,44 kN à 1 000 km/s<br>10,9 kN à 500 km/s<br>21,8 kN à 250 km/s | hypothèse | au départ |
| Moteur à antimatière | Gaz chauffé | 1 | 111 kN à 49 km/s<br>272 kN à 20 km/s | étude | `antimatiere_gaz` |
| Moteur à antimatière | Jet de pions | 1 | 54,4 N à 100 000 km/s<br>272 N à 20 000 km/s | étude | `jet_pions` |
| Miroir d'annihilation | Lumière d'annihilation | 1 | 124 N à 300 000 km/s | hypothèse | au départ |

Ce tableau est écrit par `python3 -m chantier.procedes`.

## Comparé aux études

`tests/test_modeles_moteurs.py` refait ces comparaisons à chaque essai.

| Modèle | Publié | Écart permis | Source |
|---|---|---|---|
| Cœur solide, puissance | 161,6 MW pour 1,73 t ; 555 MW pour 3,3 t | 2 % | [NASA, 2014](https://ntrs.nasa.gov/citations/20140009572) |
| Cœur solide, jet | 885 à 911 s, de 2 680 à 2 790 K | 3 % | la même |
| Lit de particules | 441 kN pour 1,5 t ; 735 kN pour 2,5 t ; 1 000 s | 5 % | [Timberwind](https://en.wikipedia.org/wiki/Project_Timberwind) |
| Oxygène dans la tuyère | poussée × 1,61 et × 2,62 ; jet de 900 à 725 et 588 s | 6 % | [NASA, 2018](https://ntrs.nasa.gov/citations/20180008495) |
| Cœur gazeux ouvert | 3 000 à 5 000 s | dans la plage | [Gas core reactor rocket](https://en.wikipedia.org/wiki/Gas_core_reactor_rocket) |
| Ampoule nucléaire | 1 500 à 3 000 s | dans la plage | [Nuclear lightbulb](https://en.wikipedia.org/wiki/Nuclear_lightbulb) |
| Grilles au xénon | NEXT-C : 0,235 N, 4 155 s, 7,3 kW | 5 % | NASA |
| Effet Hall | AEPS : 0,6 N, 2 900 s, 12,5 kW ; X3 : 61 à 63 % vers 100 kW | 5 à 8 % | NASA, université du Michigan |
| Plasma chauffé par ondes | VX-200 : 72 % à 4 900 s, 50 % à 2 000 s | 5 % | Ad Astra |
| Fragments de fission | 43 N à 5 170 km/s ; avec hydrogène, 4 651 N à 314 km/s | 2 % | [Werka, NIAC](https://www.nasa.gov/wp-content/uploads/2019/04/niac_2011_phasei_werka_ffre_tagged.pdf) |
| Explosions | 3,5 MN, 1 850 s, 91 t, une charge par 0,86 s | 2 % | General Atomics, GA-5009 |
| Explosions serrées | 642 kN à 93 km/s, 200 t | 2 % | Mini-Mag Orion |
| Plasma qui se tient lui-même | 0,75 à 1,25 kW par kilo | dans la plage | [Direct Fusion Drive](https://arxiv.org/abs/2009.12621) |
| Manchon de métal | 1 606 à 5 722 s | dans la plage | Slough, NIAC |
| Câbles chargés | 1 N pour moins de 200 kg | 1 % | [arXiv 1404.7430](https://arxiv.org/abs/1404.7430) |

Certaines de ces études ont servi à régler leur propre modèle (fragments, explosions, câbles) : l'accord y prouve que le calcul est bien écrit, pas que la machine marcherait. Pour le cœur solide, les masses des deux moteurs fixent la droite, et la température du jet est la vraie vérification.

## Ce qui reste une hypothèse

- **Les émetteurs des ports** donnent tous 100 GW, quel que soit le faisceau. Personne n'en a construit.
- **L'antimatière** : 100 kW par kilo. La physique permet plus ; l'aimant et l'écran qui y résisteraient n'existent pas.
- **La fusion pulsée, l'amorçage par antiprotons, le proton et bore, la colonne étranglée** : leurs watts par kilo sont choisis au-dessus ou près de l'étude de la NASA pour Jupiter.
- **La bulle de plasma** : les essais au sol n'ont jamais retrouvé toute la poussée calculée.
- **L'indium et l'oxygène** ne sont pas des réservoirs à part : ils comptent dans ceux de gaz et d'hydrogène.

## Pour développer

- Ajouter une façon de pousser : une ligne `_p(...)` dans `chantier/modeles_moteurs.py`, et `[tuile.procede+1]` sur sa technologie dans `technologies/donnees/`. Les essais vérifient l'énergie, la technologie et ce tableau.
- `propulsions.caracteristiques(c, moteur)` rend `regimes`. Le premier est toujours celui des champs `poussee` et `ejection` ; les suivants ne sont pas triés. Chacun : `nom`, `poussee` (kN), `ejection` (km/s), `duree` (h), `allumage` (min), `allumages`, `carburant`, `tonnes`, `source` (`bord`, `moteur`, `dehors`), `impulsions`, `puissance` et `chaleur` (MW). `masse` donne les tonnes du moteur.
- **Le calcul de vol ne lit qu'une partie de ces régimes** : ceux du même ergol qui poussent plus fort que la fiche. Changer d'ergol en route n'est pas encore volé.

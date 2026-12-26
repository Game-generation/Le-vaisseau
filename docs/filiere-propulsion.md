# La filière de propulsion

79 façons de pousser un vaisseau, des fusées qui volent aux moteurs que l'on n'a fait que calculer. Chacune dérive d'une autre. Les données sont dans `technologies/donnees/filiere_propulsion.cfg`, le code dans `technologies/filiere.py`.

```
python3 -m technologies filiere     # la filière entière
filiere                             # en jeu : la même, pour cette partie
```

## Ce que cela change en jeu

- **Rien par magie.** Découvrir un moteur n'accélère pas le vaisseau. Il faut monter la pièce ; l'accélération sort ensuite de la poussée et du poids.
- **Tout moteur théorique remonte à un moteur qui a volé ou tourné au sol.** Ses parents sont toujours des prérequis dans l'arbre : un test le vérifie.
- **492 technologies touchent à la propulsion**, dont 286 écrites une par une, dans 21 branches : les moteurs, ce qui y mène, ce qui améliore leurs pièces, et ce qui allège.
- **69 technologies allègent**, dont 56 écrites une par une. Toutes celles que la filière ajoute se paient : entretien, pièces plus chères, heures de travail, parois moins solides ou équipage mécontent.
- **Le même moteur arrive par des voies différentes** selon les lois, les caisses et les ententes de la partie : voir [la recherche et la société](recherche_et_societe.md).

La masse d'une pièce se règle avec `tuile.masse`, par exemple `[coque.masse-6]`. Au départ, la coque fait 1 280 t des 2 342 t de tuiles.

## Les modes

L'état dit ce que l'on a vraiment vu : a déjà volé, essayé au sol, projet chiffré, calcul seul. Un tiret veut dire qu'aucun chiffre lu ne permet d'en donner un.

### Chimique : l'énergie est dans le carburant

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Propergol solide | — | de 2 à 2,5 km/s | a déjà volé | `tableau` |
| Propergols maîtrisés | — | de 2,5 à 4,4 km/s | a déjà volé | `tableau` |
| Tuyères à ergols qui s'enflamment seuls | — | — | a déjà volé | — |
| Propulseurs hybrides | Propergol solide | de 2 à 4 km/s | a déjà volé | `tableau` |
| Poudre à commande électrique | Propergol solide | — | a déjà volé | — |
| Aluminium et glace | Propergol solide | — | a déjà volé | — |
| Monergol sans poison | Tuyères à ergols qui s'enflamment seuls | — | a déjà volé | — |
| Ergols gélifiés | Tuyères à ergols qui s'enflamment seuls | — | essayé au sol | — |
| Moteurs à hydrogène et oxygène | Propergols maîtrisés | 4,4 km/s | a déjà volé | `tableau` |
| Moteurs à méthane | Propergols maîtrisés | — | a déjà volé | — |
| Tuyère à noyau central | Propergols maîtrisés | — | essayé au sol | — |
| Moteur à trois ergols | Moteurs à hydrogène et oxygène | de 2,5 à 5,3 km/s | essayé au sol | `tableau` |
| Moteur à détonation tournante | Moteurs à hydrogène et oxygène ou Moteurs à méthane | — | a déjà volé | — |
| Hydrogène métallique | Moteurs à hydrogène et oxygène | 16,7 km/s | calcul seul | `moteurs` |

### Électrique : le courant vient d'ailleurs, le jet va vite et pousse peu

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Propulseurs à gaz froid | — | — | a déjà volé | — |
| Propulseurs à résistance | — | de 2 à 6 km/s | a déjà volé | `tableau` |
| Propulseurs à arc électrique | Propulseurs à résistance | de 4 à 16 km/s | a déjà volé | `tableau` |
| Propulseurs à plasma pulsé | Propulseurs à gaz froid | 20 km/s | a déjà volé | `tableau` |
| Moteurs ioniques | — | de 15 à 210 km/s | a déjà volé | `tableau` |
| Moteurs à effet Hall | — | 50 km/s | a déjà volé | `tableau` |
| Propulseurs à métal liquide | Moteurs ioniques | de 100 à 130 km/s | a déjà volé | `tableau` |
| Tuyères à gouttelettes chargées | Moteurs ioniques | — | a déjà volé | — |
| Krypton et argon à la place du xénon | Moteurs à effet Hall | — | a déjà volé | — |
| Iode solide | Moteurs à effet Hall | — | a déjà volé | — |
| Propulseur à ondes hélicon | Moteurs à effet Hall | — | essayé au sol | — |
| Moteur magnétoplasmadynamique | Moteurs à effet Hall ou Propulseurs à arc électrique | de 20 à 100 km/s | essayé au sol | `tableau` |
| Propulsion par induction pulsée | Moteur magnétoplasmadynamique | de 10 à 80 km/s | essayé au sol | `tableau` |
| Plasma chauffé par ondes | Moteur magnétoplasmadynamique | de 10 à 300 km/s | essayé au sol | `tableau` |
| Propulsion nucléaire électrique | Moteurs ioniques | de 15 à 210 km/s | projet chiffré | `vingt_kilos` |

### Thermique : quelque chose de chaud chauffe de l'hydrogène

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Propulsion nucléaire thermique | Propergols maîtrisés | de 8,1 à 9,2 km/s | essayé au sol | `moteurs` |
| Propulsion solaire thermique | Propergols maîtrisés | de 7 à 12 km/s | essayé au sol | `tableau` |
| Hydrogène chauffé par laser | Propulsion solaire thermique | 40 km/s | projet chiffré | `moteurs` |
| Cœur en métal et céramique | Propulsion nucléaire thermique | 9,1 km/s | projet chiffré | `moteurs` |
| Cœur en carbures mêlés | Propulsion nucléaire thermique | — | projet chiffré | — |
| Cœur à lit de particules | Propulsion nucléaire thermique | de 9,3 à 9,5 km/s | projet chiffré | `moteurs` |
| Réacteur à deux usages | Propulsion nucléaire thermique | — | projet chiffré | — |
| Oxygène dans la tuyère nucléaire | Propulsion nucléaire thermique | — | projet chiffré | — |
| Cœur d'uranium liquide | Cœur en carbures mêlés ou Cœur à lit de particules | — | calcul seul | — |
| Cœur nucléaire gazeux | Cœur d'uranium liquide ou Cœur à lit de particules | de 10 à 20 km/s | calcul seul | `tableau` |
| Moteur à cœur ouvert au deutérium | Cœur nucléaire gazeux | — | calcul seul | — |
| Ampoule nucléaire | Cœur nucléaire gazeux | — | calcul seul | — |
| Fusée à eau salée nucléaire | Propulsion nucléaire thermique | de 66 à 4 725 km/s | calcul seul | `sel` |
| Tungstène chauffé par antimatière | Cœur en métal et céramique | de 10 à 10,8 km/s | calcul seul | `moteurs` |
| Gaz chauffé par antimatière | Tungstène chauffé par antimatière | de 20 à 49 km/s | calcul seul | `moteurs` |
| Plasma chauffé par antimatière | Tungstène chauffé par antimatière | de 98 à 980 km/s | calcul seul | `moteurs` |

### Explosions : la réaction se fait dehors

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Propulsion par explosions extérieures | Propulsion nucléaire thermique | de 18 à 59 km/s | projet chiffré | `orion` |
| Voile à explosions | Propulsion par explosions extérieures | de 490 à 980 km/s | calcul seul | `orion` |
| Explosions serrées par le champ | Propulsion par explosions extérieures | — | projet chiffré | — |
| Microfission amorcée par antiprotons | Propulsion par explosions extérieures | de 200 à 4 000 km/s | calcul seul | `tableau` |

### Fusion : le moteur du vaisseau, et ce qui en vient

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Moteur à fusion continue | Moteurs à effet Hall | 350 km/s | projet chiffré | `jupiter` |
| Plasma dense | Moteur à fusion continue | — | calcul seul | — |
| Injection de masse dans le jet | Plasma dense | — | calcul seul | — |
| Plasma qui se tient lui-même | Moteur à fusion continue | — | projet chiffré | — |
| Fusion à manchon de métal | Plasma qui se tient lui-même | de 16 à 56 km/s | projet chiffré | `manchon` |
| Étranglement de fusion piloté par IA | Moteur à fusion continue | — | calcul seul | — |
| Moteur à fusion pulsée | Moteur à fusion continue | de 100 à 1 000 km/s | calcul seul | `tableau` |
| Jet de proton et de bore | Moteur à fusion continue | 980 km/s | calcul seul | `moteurs3` |
| Fusion amorcée par antimatière | Moteur à fusion pulsée | de 200 à 4 000 km/s | calcul seul | `tableau` |
| Jet de pions | Fusion amorcée par antimatière et Plasma chauffé par antimatière | de 3% à 33% de la lumière | calcul seul | `tableau` |

### Fragments de fission : jeter les éclats eux-mêmes

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Fission à fragments directs | Propulsion nucléaire électrique | 5 170 km/s | projet chiffré | `fragments` |
| Hydrogène dans les fragments | Fission à fragments directs | 314 km/s | projet chiffré | `fragments` |
| Voile à fragments de fission | Voiles solaires | 73 km/s | projet chiffré | `voile` |

### Voiles et appuis : le carburant reste dehors

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Voiles solaires | — | — | a déjà volé | `tableau` |
| Câble électrodynamique | — | — | a déjà volé | — |
| Voile qui dévie la lumière | Voiles solaires | — | essayé au sol | — |
| Voile électrique | Voiles solaires | — | projet chiffré | `tableau` |
| Voile poussée par laser | Voiles solaires | — | calcul seul | — |
| Voile à micro-ondes | Voiles solaires | — | calcul seul | — |
| Voile magnétique | Voiles solaires | — | calcul seul | `tableau` |
| Voile de plasma gonflée | Voile électrique ou Voile magnétique | — | calcul seul | `tableau` |
| Laser à photons recyclés | Voile poussée par laser | — | calcul seul | — |
| Voile magnétique poussée par faisceau de particules | Voile magnétique | — | calcul seul | — |
| Catapultes électromagnétiques | — | — | essayé au sol | — |
| Fronde orbitale | Catapultes électromagnétiques | — | calcul seul | — |
| Chapelet de projectiles | Catapultes électromagnétiques et Voile magnétique | — | calcul seul | — |
| Piste d'ergols semée d'avance | Moteur à fusion continue | — | calcul seul | — |
| Collecteur interstellaire | Voile magnétique | — | calcul seul | `tableau` |

### Au bout : la lumière

| Mode | Vient de | Jet | État | Source |
|---|---|---|---|---|
| Fusée photonique | Tungstène chauffé par antimatière | 100% de la lumière | calcul seul | `tableau` |
| Moteur à trou noir artificiel | Fusée photonique | — | calcul seul | — |

## Sources

| Clé | Ce qu'on y a pris |
|---|---|
| `tableau` | vitesses de jet et état d'essai : [Spacecraft propulsion](https://en.wikipedia.org/wiki/Spacecraft_propulsion), tableau des méthodes ; [Antimatter rocket](https://en.wikipedia.org/wiki/Antimatter_rocket) |
| `moteurs`, `moteurs3` | [Atomic Rockets, liste des moteurs](http://www.projectrho.com/public_html/rocket/enginelist.php), pages 1 et 3 : compilation d'études, à vérifier à la source avant de s'en servir ailleurs |
| `vingt_kilos` | 20 kg par kW visés pour la fission électrique : [National Academies, 2021](https://www.nationalacademies.org/read/25977/chapter/5) |
| `sel` | fusée à sel nucléaire : Zubrin, 1991, *JBIS* 44:371. 66 km/s et 13 MN ; 4 725 km/s dans la version ultime, sur le papier |
| `orion` | module de 10 m, 1 800 à 2 500 s pour environ 92 t : [General Atomics](https://www.classe.cornell.edu/~seb/celestia/orion/files/19760065935_1976065935.pdf). 4 000 à 6 000 s et la voile Medusa, 50 000 à 100 000 s : [Nuclear pulse propulsion](https://en.wikipedia.org/wiki/Nuclear_pulse_propulsion) |
| `jupiter` | fusion, 8,62 kW par kg et 350 km/s : [Williams, NASA](https://ntrs.nasa.gov/citations/20205007513) |
| `manchon` | Fusion Driven Rocket, 1 606 à 5 722 s : Slough, NASA NIAC |
| `fragments` | fragments de fission, 43 N à 5 170 km/s ; avec postcombustion, 4 651 N à 314 km/s : [Werka, NASA NIAC, 2012](https://www.nasa.gov/wp-content/uploads/2019/04/niac_2011_phasei_werka_ffre_tagged.pdf) |
| `voile` | voile à fragments amorcée par antimatière, 7 500 s : Howe, NIAC |

## Limites

- Les chiffres « calcul seul » viennent d'études dont personne n'a construit la machine. Ils peuvent être faux de beaucoup.
- Le tableau donne la vitesse du jet, pas la poussée : les valeurs jouées sont calculées dans [comment pousse chaque moteur](moteurs.md).
- Les pourcentages d'allègement et leurs prix sont des réglages de jeu. Seul leur sens vient des techniques réelles.
- Rien ne va plus vite que la lumière.

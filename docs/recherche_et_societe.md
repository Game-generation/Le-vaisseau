# La recherche et la société

Complète [l'arbre des technologies](technologies.md) et [populations et politiques](populations_et_politiques.md). Version 1, 24 décembre 2026. Code : `societe/recherche.py`.

L'arbre dit ce qui est possible : sans ses prérequis, une technique ne se découvre jamais. La société dit ce que l'on cherche, à quelle allure et où. Cela vaut pour toutes les techniques, armes, vaisseaux et équipements compris.

## 1. De la société vers les découvertes

| Influence | Ce qu'elle change |
|---|---|
| **Éducation** | l'allure générale, et les régions où l'on trouve |
| **Finances** | l'allure générale (un krach la fait chuter), et les domaines de ceux qui ont de l'argent |
| **Politiques** | l'allure (recherche publique, secret, censure) et les domaines : la conscription presse l'armement, le désarmement l'arrête presque |
| **Idéologies** | chaque technique : les camps qui financent poussent ce qui leur ressemble, les principes de ceux qui gouvernent freinent ce qui les heurte |
| **Besoins** | la peur de la guerre presse les armes, une pénurie presse l'extraction ou l'agronomie, la maladie presse la médecine |

Ce que l'on donne à un domaine, on le prend aux autres. Pour une même technique, la chance de découverte peut varier de 0,15 à 5 fois l'ordinaire. Deux parties ne suivent donc ni le même ordre ni le même rythme.

## 2. Des découvertes vers la société

- **Argent** : l'inventeur s'enrichit et gagne du poids, ses concurrents du même domaine perdent. Des licences ouvertes rapportent moins et plaisent davantage.
- **Gens** : la région où l'on trouve reprend espoir et gagne des outils. Les robots et l'IA y prennent aussi des emplois et creusent les écarts.
- **École** : ce qui aide à apprendre profite à tous, pour toujours.
- **Idées** : une découverte durcit chacun dans ce qu'il croyait. Les plus sensibles ouvrent une querelle.
- **Lois** : cinq politiques n'existent qu'une fois la technique trouvée.
- **Époque** : les effets lents (santé, inégalités, surveillance) continuent de passer par l'arbre.

## Les programmes de propulsion

Chaque mois, tout organisme qui travaille sur les moteurs ou les nefs compte ce qu'il peut réunir autour de lui. Il faut au moins deux apports, dont un venu d'ailleurs. Rien n'est écrit d'avance : chaque apport existe parce qu'une loi, une caisse ou une entente existe ce mois-là.

| Apport | Vient de | Pousse surtout | Ce que la découverte laisse |
|---|---|---|---|
| recherche publique | une loi, chez soi ou chez un allié | la théorie | de l'espoir dans la région |
| école gratuite | une loi | les techniques proches | de l'espoir dans la région |
| écoles payantes | une loi | la théorie | des inégalités, et des techniciens |
| argent | une banque, une corporation ou un État riche et ami | ce qui se vend | un remboursement au prêteur |
| accord d'une agence de l'ONU | une bonne entente | ce qui n'est pas une arme | les plans, pour chaque partenaire |
| bancs d'essai militaires | un allié armé | les fortes poussées et ce qui est dangereux | des voisins plus hostiles |
| plans ouverts | des licences, ou des militants | les techniques proches | les plans, pour tous les laboratoires |
| laboratoire, apprentis, ateliers | la maison, ou un industriel ami | selon le cas | rien de particulier |

Chaque apport qui convient ajoute 25 % à la chance de trouver, jusqu'au double. Un apport qui ne convient pas ne sert à rien. Les prérequis restent obligatoires. Quand plusieurs apports ont compté, un seul, tiré au sort, décide de la suite. Un inventeur étranger au programme ne lui doit rien. Chaque membre verse 0,25 de caisse par mois.

La loi « écoles payantes » exclut l'école gratuite. Sur quatre parties de vingt ans, le monde trouve de 10 à 22 % de techniques en plus qu'avec les mêmes lois sans programmes. Ces valeurs sont des réglages de jeu. Code : `societe/programmes.py`.

La commande `recherche` montre les alliances, par quelle voie chaque découverte est venue, l'allure, ses causes, les domaines les plus poussés et les plus freinés, et où l'on trouve.

## 3. Pour le code

`reseau.brancher` remplit deux crochets de `technologies.monde.Monde` : `elan(id)` multiplie la chance de découverte, `berceau(id, r)` choisit le lieu. `recherche.mesurer(s, m)` les prépare une fois par mois, `recherche.recolter(...)` applique le retour.

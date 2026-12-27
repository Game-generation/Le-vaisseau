# Système de combat spatial du Vaisseau — document maître

Conception d'un système de combat complet pour *Le Vaisseau* (2156-2256), par le skill `creation-systeme-de-jeu`. C'est un **système de jeu**, pas un simulateur et pas du code : des graphes, du pseudo-code et des opérateurs logiques et mathématiques qui forment un ensemble cohérent.

Le document est générique : il doit servir pour des vaisseaux d'ordres de grandeur variés, plus ou moins autonomes, avec ou sans équipage nombreux. La nomenclature réutilise ce qui existe déjà (`docs/combat-spatial.md`, `docs/regles.md`, `vaisseau/espace.py`, `vaisseau/missiles.py`, `objets/donnees/`) sans le redéfinir.

## 0. Périmètre et principes

### Périmètre
Uniquement le combat : manœuvre, détection, armes, défenses, drones, hack, dégâts, équipage en combat, abordage, commandement du combat. La fabrication des armes, l'entraînement hors combat et la diplomatie de la reddition n'en font pas partie (règle 1 du skill).

### Principes directeurs
1. **Le combat lit le vaisseau réel et y écrit ses conséquences.** Aucune statistique propre : un radiateur mal réparé réduit les tirs avant surchauffe, une artilleuse épuisée ralentit la réaction (décision C-D8/C-D9, `docs/regles.md` §5).
2. **Science crédible, ingénierie un peu élargie.** Les lois physiques connues tiennent toujours : pas de FTL, pas de gravité artificielle, pas de bouclier total. Seule l'ingénierie a progressé. Trois limites pèsent sur tout : la masse à éjecter, l'énergie disponible, la chaleur à évacuer.
3. **Tactique à la Honor Harrington, et seulement la tactique** : on gagne par la position, l'élan, la préparation et le sang-froid. La poursuite dure des heures, l'échange de tirs quelques minutes.
4. **Pas de barre de vie.** Un impact touche un module et ceux qui s'y trouvent.
5. **Trois dimensions et gravitation** (SPATIAL3D, `docs/gravite.md`) : trajectoires newtoniennes, champs de gravité des planètes, accélération ressentie à bord.
6. **CPU seul, faible calcul, pas de GPU.** Coût borné et mesurable de chaque pas de combat (section 14).
7. **Granularité perçue** : on respecte les lois sans simuler chaque atome (règle 6 du skill).
8. **Le joueur choisit.** Toute proposition de l'officier ou de l'IA cède à la décision du capitaine.

---

## 1. Modèle du temps : pas de combat, pauses tactiques, ordres programmés

### 1.1 Hiérarchie des temps
Le combat n'avance jamais en continu pour le joueur. Il avance par **pas de temps** dont la durée dépend du contexte, et se met en **pause tactique** automatiquement à chaque événement ou sur demande du joueur.

| Niveau | Durée d'un pas | Déclencheur |
|---|---|---|
| Pas de combat (mode tableaux/3D) | 1 à 120 s selon la proximité (jusqu'à 120 s loin de l'action, 1 s au contact) | automatique |
| Pause tactique | le temps s'arrête | à chaque événement (impact, salve en vol, contact, alarme) ou sur ordre du joueur, à tout moment |

Pendant une pause tactique, le joueur peut **programmer** des actions pour le prochain pas ou les prochains pas : changer de cible, ordonner une manœuvre, régler une salve, déplacer un groupe de drones, donner des consignes aux postes. Ces ordres sont **bornés** : on ne peut programmer que ce que l'on saurait faire en temps réel à bord (mêmes délais de transmission, mêmes limites d'attention des officiers). **Aucun ordre instantané** n'existe : un ordre émis en pause entre en vigueur au pas suivant, avec le délai de traitement du poste concerné (section 7).

### 1.2 Événements et reprise
Tout événement survenant au milieu d'un pas (impact, perte de capteur, panne) déclenche une pause tactique **au moment de l'événement**, pas à la fin du pas : le joueur voit la situation exacte au moment de décider. Après la pause, le pas reprend là où il en était.

### 1.3 Opérateurs
```
PAUSE(événement E à t)  : figer l'état à t, notifier le capitaine
REPRISE                  : reprendre le pas courant à t
ORDRE(programmé, t_application ≥ t_courant + délai_poste)
PAS(Δt)                   : avancer la simulation de Δt (cinématique §2, salves §4, capteurs §3)
```
Le temps de combat est un temps logique explicite, distinct du temps réel d'affichage (contrainte du noyau universel : « temps explicite »).

---

## 2. Cinématique : élan, manœuvre, gravitation

### 2.1 État d'un mobile
Chaque vaisseau, missile, drone ou leurre est un **mobile** avec :
- position **r** (3D, km), vitesse **v** (km/s), accélération propre **a**
- masse m, réserve de carburant (ergol) avec débit, poussée maximale par axe
- attitude (quaternion) et vitesse angulaire, couples disponibles (tuyères, rétrofusées, RCS)

### 2.2 Lois de la manœuvre
```
dv = a · dt                       (accélération propre, limitée par la poussée et la masse restante)
dr = v · dt
m(t+dt) = m(t) − débit · dt      (la masse qui fond fait accélérer : a = F / m(t))
Énergie cinétique d'impact = ½ · m_impact · |v_rel|²   (référentiel de la cible)
```
- **Rien ne freine tout seul.** Freiner prend autant de temps qu'accélérer : la manœuvre consiste à déplacer le *point de croisement*, jamais le rendez-vous lui-même (`vaisseau/espace.py`).
- **Gravitation** : intégration newtonienne des corps centraux (kick-drift-kick), limitée à v < 0,01 c ; au-delà, boosts de Lorentz successifs sur la vitesse propre (SPATIAL3D). Marées = différence de gravité entre le point et le centre de masse.
- **À bord**, pesanteur apparente g_app = −a_propre − ω×(ω×r) − α×r − 2ω×v_rel (termes centrifuge, Coriolis, Euler). Les manœuvres fortes ont donc un coût humain (section 9).

### 2.3 Manœuvres utiles et leur coût
| Manœuvre | Effet | Coût |
|---|---|---|
| Poussée continue | déplace le croisement, change la vitesse relative | ergol, chaleur, g ressenti |
| Mise à portée | rejoindre la portée d'une arme en ajustant l'élan | ergol, temps |
| Alignement des armes | présenter le flanc/tube vers la cible (rotation) | couple RCS, temps de rotation |
| Évasion | changement de vecteur après détection d'une salve | ergol, prévisibilité (la trajectoire reste lisible) |
| Fuite | rompre le contact au-delà de la portée d'engagement adverse | ergol ; laissez l'ennemi décider de poursuivre ou non |
| « Rouler le vaisseau » | présenter le flanc le plus protégé (blindage, bouclier) | couple, temps |

La décision de manœuvre appartient au **pilote** (humain ou IA) ; le capitaine fixe la **consigne** (approcher, tenir la distance, fuir, protéger le convoi) et peut reprendre la barre.

### 2.4 Échelle et discrétion du calcul
Les positions sont intégrées par pas. Pour alléger le calcul : pas adaptatif (grand loin, petit au contact), et les accélérations des drones d'un même groupe ne sont plus recalculées à chaque seconde (gain mesuré dans `combat-spatial.md`).

---

## 3. Détection, signatures et solution de tir

### 3.1 Signatures d'un vaisseau
Tout vaisseau émet, même « éteint » :
- **thermique** (chaleur des radiateurs et de la coque) — la plus difficile à cacher
- **radar** (si quelqu'un éclaire) — dépend de la surface réfléchissante et de la peinture absorbante
- **optique** (reflet de la lumière) — dépend de la taille et des miroirs
- **émissions** (communications, radars actifs, tirs) — trahissent la position exacte
- **sillage** (jet des moteurs) — visible de loin pour les moteurs chimiques/ioniques

La signature totale S = somme pondérée des contributions, réduite par les technologies de furtivité (peau furtive, chambre du silence, champ mimétique). Un vaisseau qui pousse ou tire voit sa signature augmenter brutalement.

### 3.2 Capteurs
- **Passif** (infrarouge, lunette, écoute d'émissions) : direction seule, aucune alerte chez la cible.
- **Actif** (radar, lidar) : direction + distance, mais la cible l'entend.
- La **portée** dépend de la puissance et de la sensibilité du récepteur ; un opérateur humain porte la portée effective de 75 % (sans personne) à 125 % (bon lecteur) ; une IA de bord lit tous les capteurs tant qu'elle répond.

### 3.3 Solution de tir
La **solution de tir** σ ∈ [0, 100 %] est ce que nos capteurs savent de la cible (position, vitesse, accélération). Elle multiplie la chance de toucher :
```
modificateur_tir = 0,8 + 0,4 · (σ / 100)        ∈ [0,8 ; 1,2]
```
Des passifs seuls plafonnent σ à 65 %. Pour aller au-delà, il faut un actif (radar) ou des drones éclaireurs placés ailleurs (mesure par triangulation). Un missile non guidé perd le bénéfice de σ.

### 3.4 Brouillage, leurres, furtivité
Réutilise `vaisseau/regards.py` et le tableau de `combat-spatial.md` : feux (contre têtes thermiques), paillettes (contre têtes radar), leurre complet, sosie (imite un vaisseau froid — ne vaut que dans le silence), drone en leurre, bruit (se perce de près : à 3 000 km il n'en reste que la moitié), têtes chercheuses (contre missiles en approche), faux échos (contre la solution de tir adverse). La **fabrication des leurres** dépend de l'atelier de bord et des technologies (leurres calibrés, leurres renforcés) ; les stocks sont finis (section 10).

---

## 4. Armes : missiles, canons, faisceaux, effets non cinétiques

### 4.1 Familles d'armes et élan
| Famille | Principe | Portée | Contre-mesure adverse |
|---|---|---|---|
| Missile | petit vaisseau guidé, élan propre | longue (10 000–40 000 km) | leurres, antimissiles, brouillage |
| Canon cinétique | obus à vitesse de bouche + vitesse relative | moyenne (600–14 000 km) | blindage, évasion, leurres |
| Faisceau (laser, particules, muons) | énergie déposée à distance, divergence limitée | moyenne à longue | bouclier magnétique (particules), miroirs, manœuvre |
| Arme non cinétique | effet chimique, EMP, viral, biologique | courte à moyenne | durcissement, cage de Faraday, salle isolée, contre-mesures médicales/cyber |

**Élan** : la moitié des dégâts d'un missile vient de sa charge, l'autre de ½·m·v² d'arrivée (référence 300 kg à 45 km/s, plafond le double). Un obus gagne de la puissance en se croisant (sa vitesse s'ajoute à celle de la cible). Une charge nucléaire ne dépend pas de l'élan. Un laser n'y gagne rien.

### 4.2 Le missile comme assemblage de composants
Un missile est dessiné pièce par pièce à quai (`vaisseau/missiles.py`, `objets/donnees/08_armes.txt`) : **corps** (places, longueur), **moteur** (poussée, réserve de vitesse Δv), **charge** (dégâts, type d'effet), **nez** (chercheur : thermique, radar, optique, multimode ; vue ; furtivité ; canaux de guidage), plus équipement embarqué (leurres intégrés, seconde passe, jets de gaz froid). Chaque pièce pèse, coûte, et exige des technologies.

| Profil de missile | Nez / particularité | Emploi |
|---|---|---|
| Série | thermique, basique | saturation bon marché |
| Grappe | têtes multiples (3) | saturer les antimissiles |
| Fantômes | 4 leurres + 1 vrai | pénétrer la défense |
| Tenace | seconde passe | cible qui manœuvre |
| Ombre | furtif | frappe avant l'alarme |
| Torpilles (fission/fusion/rayonnement/tête laser) | politique nucléaire, fort dégâts | frappe décisive, sous titre |

### 4.3 Salves et guidage
- Un missile part avec l'élan du lanceur et le garde ; la même poussée accélère d'autant plus que sa masse fond.
- **Quatre départs** : sprint et croisière (largués, puis allumage), tir direct (chaud, immédiat, exige cible à < 20° de la proue ou lanceur orientable), tir à froid (rien ne s'allume avant l'ordre).
- **Guidage** : tant qu'on le guide (canaux de conduite de tir partagés), il corrige ; sans guide, il se détruit 60 s après l'impact prévu (minuterie réglable 10–900 s) ; éteint, il attend 10 min et peut s'écarter une fois d'un souffle de gaz froid.
- **Réorientation** : une salve en vol guidée peut changer de cible ; son élan ne change pas, il lui faut du Δv de réserve pour corriger.
- **Saturation** : la défense adverse a un nombre fini d'antimissiles et de points de défense rapprochée ; une salve assez dense laisse passer des « leakers » (opérateur binomial, inspiré d'Aurora 4X) que seuls les derniers rideaux arrêtent.

### 4.4 Armes non strictement cinétiques
| Effet | Cible | Défense |
|---|---|---|
| Chimique | équipage (air, combinaisons) | scaphandres, sas, quarantaine |
| EMP | électronique embarquée | cage durcie, redondance, ligne analogique |
| Viral informatique | logiciels, IA de bord | salle isolée, pots de miel, antivirus, IA confinée |
| Biologique | équipage | infirmerie, quarantaine, vaccins |

Ces effets ne « tuent » pas la coque : ils dégradent des systèmes ou des personnes, et leurs conséquences se lisent dans le mode Vaisseau après le combat.

---

## 5. Défense en couches et contre-mesures

Ordre d'interception, du plus loin au plus près :
```
1. Brouillage / faux échos / sosie        (tromper capteurs et conduite de tir)
2. Leurres (feux, paillettes, complets)  (tromper les nez de missiles)
3. Antimissiles                          (détruire les missiles en approche)
4. Tir rapproché (canons, faisceaux)      (dernier rideau, aussi contre drones et essaims)
5. Bouclier magnétique                   (plasma, particules chargées, partie des radiations)
6. Blindage                              (débris, éclats, un peu les lasers)
```
- Le **bouclier magnétique** n'arrête pas les lasers, les missiles ni les débris neutres ; il gêne nos propres capteurs et coûte énergie + chaleur.
- **Tourner le vaisseau choisit le flanc exposé** : le blindage est gradué, la coque protégée par zones (ponts, proue, flancs).
- Chaque couche a un **coût** (énergie, chaleur, munitions, stock de leurres) et un **seuil de saturation** : au-delà, les leakers passent.

---

## 6. Drones et petits vaisseaux semi-autonomes

### 6.1 Nature
Un drone est un **petit vaisseau semi-autonome** : châssis à tronçons (court/long/lourd, porteur, ligne), points d'emport, armes, nez, conduite de tir embarquée (assistée, sous veto humain, ou en réseau partagé). Il obéit à une mission et à une conduite réglée d'avance.

### 6.2 Profils et déploiement
| Profil | Rôle |
|---|---|
| Éclaireur | capteurs actifs/passifs, mesure de distance de côté |
| Escorte | accompagnement, défense de zone |
| Chasseur / tueur | armes embarquées, interception |
| Porteur | lance des drones plus petits (essaim gigogne) |
| Mineur / ravitailleur | logistique, pose de capteurs |
| Suiveur (adversaire) | petit engin sans équipage : 1 tube, 4 missiles, 1 canon, 60 t |

**Modes de déploiement** : inerte (posé à froid, s'écarte d'un souffle), préprogrammé (mission enregistrée, puis autonome), direct (guidé en temps réel par liaison). La réserve de Δv paie trois fois (partir, s'arrêter, rentrer) : un groupe ne doit pas brûler plus du tiers de sa réserve.

### 6.3 Groupes
Jusqu'à quatre groupes (A à D), chacun avec sa mission, sa place, son élan, volant au rythme de son membre le plus lent. Séparer est possible partout ; réunir demande le hangar ou < 50 km et < 0,5 km/s. En liaison coupée, les groupes suivent la conduite réglée d'avance ; un intrus prend les drones de série un groupe à la fois, le plus proche.

---

## 7. Conduite de tir, postes et assistance IA

### 7.1 Pupitres et officiers
Chaque système a son pupitre, chaque pupitre son officier (ou l'IA de bord) : **poste de tir** (armes, 1000 si en marche, sinon passerelle à 650), **poste des drones**, **poste de guerre électronique**, **pilote**, **poste hacker / équipe rouge**. L'officier propose ; le capitaine valide, refuse, force, ou confie le pupitre à l'officier ou à l'IA.

### 7.2 Assistance IA selon l'IA installée
L'IA de bord est un module avec quatre traits (origine, loyauté, puissance, discrétion — `docs/regles.md` §5). L'aide reçue dépend de l'IA : une IA puissante et coopérative peut tenir plusieurs pupitres ; une IA piratée ou hostile travaille contre nous. Le **veto humain** (pupitre de veto, 3 secondes pour dire non) reste possible sur les tirs sensibles (charges nucléaires, tirs sur civils).

### 7.3 Bancs d'équipement et assistance par fonction
Chaque composante du combat a son banc : salle de conduite de tir, central de tir en réseau, poste de brouillage, atelier à munitions (fabrication en vol), atelier des drones, baie d'intrusion, centre rouge, infirmerie/triage. L'assistance fournie dépend de l'état du banc (énergie, chaleur, compétence de l'opérateur, IA disponible).

### 7.4 Ordres du capitaine
Ordres spécifiques : changer la cible du bord, désigner une cible pour une salve/tourelle/groupe, ordonner une manœuvre, régler une minuterie, confier un pupitre, donner des règles d'engagement (section 12). Tous passent par le délai du poste ; aucun n'est instantané.

---

## 8. Guerre électronique et piratage (humains et IA)

### 8.1 Acteurs
- **Hacker de bord** (poste hacker) et **équipe rouge** (chef + centre rouge), humains ou IA (IA rouge, cyber autonome). L'adversaire peut pirater nos systèmes ; nous pouvons pirater les siens (baie d'intrusion, outils spécialisés).
- Un combat de mesh oppose hackers et firewalls/IA défensives, en parallèle du combat physique.

### 8.2 Cibles, du marginal au critique
| Niveau | Cible | Effet |
|---|---|---|
| Marginal | lumières, capteurs secondaires, pots de miel | bruit, fausses pistes, empreinte de l'attaquant |
| Opérationnel | brouillage, leurres, conduites de tir de drones | dégrader la défense ou l'attaque |
| Critique | capteurs principaux, conduite de tir, réacteurs, IA de bord, soute à munitions, salle isolée | fausses cibles à l'écran, tirs retardés ou déviés, surchauffe, prise de contrôle d'un drone |
| Décisif | passerelle, réacteur, IA maîtresse | le vaisseau passe sous contrôle adverse (mais un vaisseau habité ne se pirate pas entièrement : quelqu'un peut couper les réseaux et reprendre la main — C-D10) |

### 8.3 Actions et contre-mesures (inspiré d'Eclipse Phase)
Actions graduées : intrusion subtile, force brute (bibliothèque d'exploits), sniffer (écoute du trafic), spoofer (faux signaux et faux vaisseaux), cheval de Troie, ver, porte dérobée, chevalière de Troie dans un drone adverse. Contre-mesures : firewall, contre-mesures automatiques, traçage et contre-intrusion, audit après incident, **pots de miel** (faux vaisseau dans le vrai), **salle isolée** (aucun câble n'en sort), **ligne analogique**, **cage durcie** (survit à l'EMP), copie pirate qui ouvre une porte (−25 % résistance au piratage par porte, max −50 %).

### 8.4 Conséquences
Un piratage réussi s'écrit dans l'état réel du vaisseau : capteur piraté à l'escale = faux contact à l'écran en combat ; IA piratée = ordres modifiés ; drone piraté = il tire pour l'ennemi jusqu'à destruction ou reconquête.

---

## 9. Dégâts, équipage, stress et médecine

### 9.1 Dégâts matériels
Un impact touche un **module précis** (salle/pièce) : percer la coque (dépressurisation), couper un réseau (énergie, air, eau, données), déclencher un incendie, détruire un équipement (qui emporte les capteurs qu'il porte). Réparer demande une personne, du temps et des pièces. L'état d'un module ∈ [0, 1000] ; son rendement est limité par son facteur le plus faible (état, énergie, compétence de l'opérateur).

### 9.2 Dégâts organiques et stress
- Blessure = (endroit, gravité, évolution : saignement, brûlure, fracture, infection). Soigner demande un soignant présent, du temps, des doses ; un patient conscient peut refuser.
- **Stress de combat** : réduit l'attention et la vitesse de réaction, allonge la réflexion ; un officier en conflit transmet les ordres avec retard ; la peur peut mener au refus d'obéir dans les cas limites.
- **Cas limites** : brèche + manœuvre à haut g, perte d'air, surchauffe — l'équipage en subit les effets (fatigue, blessures de dépressurisation, brûlures), et ses décisions (fermer une porte, passer en tenue EVA, refuser un ordre dangereux) font partie du jeu.
- **Médical** : triage (qui d'abord), chirurgie, survivabilité ; l'infirmerie soigne, les blessures non soignées s'aggravent et durent après le combat.
- L'**efficacité** d'une personne = compétence × capacité du moment, limitée par le pire de : blessures, fatigue, eau, oxygène, stress.

### 9.3 Interaction dégâts/équipage
Les dégâts matériels et organiques se répondent : une brèche vide l'air du module (l'équipage y travaille en tenue EVA ou fuit) ; un incendie dans la salle de tir réduit les tirs ; un réacteur touché force des choix d'alimentation ; des officiers blessés ou morts sont remplacés (succession, `docs/commandement.md`).

---

## 10. Ressources en combat : carburants, munitions, réserves

- **Munitions** : missiles, antimissiles, leurres, obus se comptent dans la soute ; un combat les use pour de bon, on ne rachète qu'à quai. La place est donnée par les tuiles (tubes 12 missiles, antimissiles 8, lance-leurres 4, soute 12+12+4) ; un lanceur détruit emporte les siens.
- **Carburants (ergols)** : chaque moteur a son réservoir et son ergol ; la réserve de Δv d'un mobile = f(masse, ergol restant, impulsion spécifique). La gestion des carburants est un vrai choix tactique (réserve de fuite, sprint vs croisière).
- **Énergie et chaleur** : réacteur alimente armes, bouclier, brouilleurs, moteurs électriques ; la chaleur produite doit être évacuée par les radiateurs ; sans assez de radiateurs, armes et réacteur sont bridés, puis les machines s'usent. Batterie de secours 40 kWh si le réacteur tombe.
- **Assistance IA** : l'IA consomme du courant et de la chaleur comme tout module.

---

## 11. Abordage, convoi et combats multi-vaisseaux

### 11.1 Abordage réel et simulé
L'abordage est une vraie phase de jeu, simulée pas à pas (1 minute) compartiment par compartiment sur le plan 3D du vaisseau (`vaisseau/abordage.py`, `vaisseau/section.py`) : automates ou soldats ennemis entrent par sas/tunnel/navette ; l'équipage les arrête (tourelles de coursive, portes intelligentes, équipe de sécurité) ou non ; un sas d'accueil et des cellules permettent de recevoir/prendre des prisonniers. Le vaisseau adverse peut être abordé ; nous pouvons l'être. Les combats à plusieurs vaisseaux ne ferment jamais cette possibilité.

### 11.2 Plusieurs adversaires
Jusqu'à huit adversaires (E à L), chacun un vrai vaisseau avec sa place, son élan, ses tubes, sa chaleur, ses yeux, ses leurres et ce qu'il sait de nous. Ils se parlent (partage de capteurs), leur défense se recouvre (contre-missiles croisés), un suiveur obéit à son meneur. La **cible du bord** sert de repère à tout (manœuvre, tubes, tourelles, drones, piratage) et se change d'un ordre.

### 11.3 Convoi et alliés
Le convoi est fait de vrais cargos à 100–200 km, suivant à la mesure de leurs moteurs. Une salve vise un cargo ou un vaisseau ; nos contre-missiles ne couvrent que ce qui passe à leur portée. Côté allié : vaisseaux amis armés possibles, coordination des salves (pas encore dans le code actuel — prévu ici).

---

## 12. Règles d'engagement et commandement du combat

- **Règles d'engagement (ROE)** fixées par le capitaine avant ou pendant le combat : ne pas tirer le premier, protéger le convoi, réserver les torpilles nucléaires au veto humain, interdire le tir sur les civils, autoriser ou non le piratage offensif. Les ROE contraignent officiers et IA (une IA qui ne les respecte pas est une IA dangereuse).
- **Ordres spécifiques** : cible du bord, cibles dédiées par salve/tourelle/groupe, consignes de manœuvre, minuteries, délégation de pupitres, consignes de drones en liaison coupée.
- **Gestion fine en tant que capitaine** : le capitaine peut reprendre n'importe quel pupitre, mais paie le délai et la charge attentionnelle (il ne peut pas tout tenir en même temps).
- **Rompre, négocier, se rendre** : fuir, négocier une trêve, se rendre sont de vraies issues, avec suites diplomatiques ; un suiveur dont le meneur se rend cesse le feu.

---

## 13. Technologies, paliers et « game changers »

### 13.1 Source
L'arbre existant (`technologies/donnees/`, 34 branches, 6 paliers, ~1 400 technologies, filière « guerre » : guerre électronique, armement, défense, drones, équipe rouge) est la base : on le réutilise et on l'augmente (plus de diversité dans les pièces de missiles/drones/armes, les stats d'équipage et d'IA impliquées en combat).

### 13.2 Paliers et effets
| Palier | Exemples | Effet sur le combat |
|---|---|---|
| Départ | IR 4 kW, lunette, radar 60 kW, missiles de série, bouclier magnétique basique | combat de salves et capteurs simples |
| Intermédiaire | capteurs avancés, leurres calibrés, missiles fantômes/tenaces, drones chasseurs, brouillage ciblé | guerre électronique et drones au cœur du combat |
| Avancé | lasers UV, lance-particules, canons à muons, drones de ligne, essaims, IA tactique, hack offensif | combat de faisceaux + essaims + cyber |
| Tardif (game changers) | armes à effet non cinétique avancées (EMP massif, virus autonomes), nanotechnologie (inspiré des Inhibiteurs), propulsion exotique, champ mimétique | **change les règles du combat**, pas seulement les chiffres |

Un « game changer » au sens propre : une technologie qui invalide une stratégie entière (ex. : le bouclier magnétique avancé contre les particules rend les lance-particules obsolètes ; un virus autonome rend les drones non isolés dangereux pour leur propre camp ; le champ mimétique déplace le combat vers la détection rapprochée). Ces technologies doivent exister, être rares, coûteuses, et avoir des contre-technologies.

---

## 14. Budget de calcul et contraintes CPU

- Pas de GPU ; bibliothèque standard ; cible Chromebook (noyau universel). 
- Pas de simulation continue de chaque corps : intégration par pas, pas adaptatif, groupes de drones au rythme du plus lent.
- Mesures de référence existantes (`combat-spatial.md`) : 0,13 ms par seconde simulée contre un adversaire, 0,21 ms contre sept, jusqu'à 117 missiles en vol, 8 drones, 12 tubes. Le système ci-dessus vise le même ordre de grandeur : **coût borné par pas**, estructuras parcimonieuses, calculs par lots.
- Un seul endroit par sujet pour les données (fichiers `donnees/`), règles hors de l'affichage.

---

## 15. Glossaire

| Terme | Définition |
|---|---|
| Mobile | tout objet en mouvement propre : vaisseau, missile, drone, leurre |
| Élan | quantité de mouvement propre d'un mobile ; un missile le garde après largage |
| Pas de combat | unité d'avancement de la simulation (1–120 s) |
| Pause tactique | arrêt du temps à un événement ou sur demande, permettant de programmer des ordres |
| Solution de tir σ | connaissance de la cible (0–100 %) ; multiplie la chance de toucher |
| Signature | ensemble des émissions (thermique, radar, optique, émissions, sillage) d'un vaisseau |
| Leurre | contre-mesure éjectée pour tromper un capteur ou un nez de missile |
| Sosie | leurre qui imite un vaisseau froid entier ; ne vaut que dans le silence |
| Salve | ensemble de missiles tirés ensemble, guidables tant que la liaison tient |
| Leaker | missile ayant traversé toutes les couches de défense |
| Suiveur | petit vaisseau sans équipage obéissant à un meneur |
| Conduite (de tir) | système embarqué qui calcule et exécute le tir (assistée, sous veto, en réseau) |
| ROE | règles d'engagement fixées par le capitaine |
| Game changer | technologie qui change la nature du combat, pas seulement ses chiffres |

---

## 16. Graphes d'ensemble et pseudo-code

### 16.1 Boucle principale du combat
```mermaid
graphe
  A[Début du pas] --> B[Intégrer cinématique 3D + gravité, Δt]
  B --> C[Mettre à jour capteurs et solution de tir σ]
  C --> D{Salves en vol ?}
  D -->|oui| E[Guider / réorienter / minuterie]
  D -->|non| F[Armes prêtes ? tirer selon ordres et ROE]
  E --> G[Impacts : dégâts module + équipage]
  F --> G
  G --> H{Événement ou demande joueur ?}
  H -->|oui| I[PAUSE TACTIQUE : programmer ordres bornés]
  I --> J[Reprise du pas]
  H -->|non| J
  J --> K{Combat fini ?}
  K -->|non| A
  K -->|oui| L[Écrire conséquences dans le mode Vaisseau]
```

### 16.2 Chaîne de dégâts d'un impact
```
impact(mobile, cible, arme) :
  énergie = ½ · m · |v_rel|² + énergie_propre(charge)     (missile : moitié charge, moitié élan)
  module = choisir_module(cible, point_d_impact, orientation)   (flanc exposé, blindage de zone)
  applique_dégâts(module, énergie)                        (état, réseaux, incendie, équipement)
  pour chaque personne dans module : applique_blessure(énergie, type_arme, effets_non_cinétique)
  si charge non cinétique (chimique/EMP/viral/bio) : applique_effet_spécial(cible, type)
  si piratage en cours sur la cible : renforce ou dégrade selon réussite
```

### 16.3 Défense d'une salve (côté défenseur)
```
pour chaque missile de la salve, dans l'ordre d'arrivée :
  si brouillage/faux échos actifs : σ_adverse ↓, chance de déviation ↑
  si leurre disponible et consommé : test de leurre (ECM vs ECCM, formule type 1/(1+n·(1−0,2·(ECCM−ECM))^0,4))
  si antimissile disponible : test de destruction (solution de tir × compétence × état du poste)
  si tir rapproché disponible : test de destruction au canon/faisceau
  sinon : LEAKER → impact
```

### 16.4 Programmation des ordres (pendant une pause)
```
ORDRE(type, paramètres, t_application) :
  file_du_poste = file selon type (tir, manœuvre, drones, brouillage, hack)
  délai = délai_base_poste × (1 + stress_opérateur) × état_module
  si t_application < t_courant + délai : rejeté ("pas assez tôt")
  sinon : en file pour exécution à t_application au plus tard
```

---

*Document maître — les annexes (fichiers de données détaillés, arbre technologique augmenté, catalogues de pièces) restent dans leurs dépôts respectifs (`technologies/donnees/`, `objets/donnees/`) et sont référencés, pas recopiés.*

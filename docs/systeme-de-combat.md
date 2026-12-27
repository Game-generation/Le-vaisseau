# Système de combat spatial du Vaisseau — document maître

Conception par le skill `creation-systeme-de-jeu`. Système de jeu, pas simulateur, pas de code : graphes, pseudo-code, opérateurs logiques et mathématiques. Ce document s'appuie sur — et dépasse — ce qui existe déjà : `docs/combat-spatial.md`, `docs/regles.md` §5, `vaisseau/espace.py`, `vaisseau/combat.py`, `vaisseau/veille.py`, `vaisseau/regards.py`, `vaisseau/arsenal.py`, `vaisseau/escadrille.py`, `vaisseau/adversaires.py`, `vaisseau/abordage.py`, et les catalogues `objets/donnees/` et `technologies/donnees/`. Les valeurs citées sont celles du code et des catalogues ; quand le document propose, c'est dit.

Nomenclature : on réutilise les termes existants (Mobile, Salve, leurre, sosie, solution de tir, suiveur, conduite de tir, flanc, poste) sans les redéfinir.

---

## 0. Périmètre et principes

**Périmètre** : le combat spatial et tout ce qu'il touche à bord — manœuvre, détection, armes, défenses, drones, guerre électronique, dégâts, équipage en combat, abordage, commandement du combat. Hors périmètre : fabrication des armes au chantier, diplomatie de la reddition, récompenses.

**Principes** (décisions C-D8 à C-D12, `docs/echange/claude/decisions.md`) :
1. Le combat n'a **aucune statistique propre** : il lit l'équipage, les modules et les technologies de la Partie et y écrit ses conséquences (`vaisseau/combat.py`, `vaisseau/espace.py`).
2. Science crédible, ingénierie élargie : lois physiques toujours vraies (pas de FTL, pas de gravité artificielle, pas de bouclier total) ; seules trois limites bornent tout — masse à éjecter, énergie disponible, chaleur à évacuer.
3. Tactique à la *Honor Harrington* (position, élan, salves, couches de défense), atmosphère à la *The Expanse*, piratage à la *Eclipse Phase*, « game changers » à la Reynolds. Orientations, pas copies.
4. Pas de barre de vie : un impact touche un module et ceux qui s'y trouvent.
5. 3D + gravitation (SPATIAL3D, `docs/gravite.md`). CPU seul, pas de GPU, faible calcul.
6. Granularité perçue : lois respectées, cohérence maximale, pas de simulation atome par atome.
7. Le joueur choisit : toute proposition d'officier ou d'IA cède à sa décision.

---

## 1. Temps et commandement

### 1.1 Deux échelles de temps existantes, une hiérarchie proposée
Le code a deux moteurs de combat : le **combat par tableaux** à pas de 2 minutes (`combat.py`, `MINUTES = 2`, 12 pas de croisement) et le **combat réel** à pas de 120 s puis 1 s (`espace.py`, `PAS = 120`, `LIMITE = 6000` s). Le système unifie cela :

| Contexte | Pas | Remarque |
|---|---|---|
| Loin de l'action (hors portée d'arme adverse, `ECART = 30 000` km) | 120 s | trajectoires seulement |
| En poursuite / approche | 30–120 s | |
| Salves en vol | 5–10 s | guidage, contre-mesures |
| Au contact (armes à feu, `DEPART = 60 000`, `CROISEMENT = 5 000` km) | 1 s | impacts, dégâts |

### 1.2 Pause tactique et ordres programmés (demande du prompt)
- **Pause automatique** à chaque événement (impact, salve lancée, perte de capteur, panne, blessé, alerte d'illumination) **au moment exact de l'événement**, et **sur demande du joueur à tout moment**, quel que soit le pas courant.
- Pendant la pause, on **programme** des ordres pour les prochains pas : quantités de missiles/antimissiles/leurres, laser oui/non, bouclier, radiateurs rentrés/sortis, flanc exposé, module à réparer, mission des drones, piratage protéger/attaquer, délégation de pupitre (`ORDRES` dans `combat.py`). Chaque ordre entre en vigueur au pas suivant avec le **délai du poste** (reflexion, stress) — **aucun ordre instantané**.
- Les ordres programmables sont bornés par ce que le bord saurait faire en temps réel : mêmes délais de transmission, mêmes limites d'attention. Un ordre qui demanderait plus que la règle du pas ne permet est refusé.

### 1.3 Pseudo-code
```
BoucleCombat(tant que combat actif):
  pas = choisir_pas(contexte)                    # 1 à 120 s
  pour chaque ordre en file avec t_application <= t: appliquer
  avancer_cinematique(pas)                        # §2
  mettre_a_jour_capteurs(pas)                    # §3
  voler_salves(pas)                               # §4
  defendre(pas)                                   # §5
  si evenement(t) ou demande_joueur: PAUSE(t)     # figer, notifier, programmer
  si tous les adversaires hors combat ou rompus: fin
fin: ecrire consequences dans Partie (etat modules, sante, stocks, rancunes)
```

---

## 2. Cinématique 3D : élan, manœuvre, gravitation

### 2.1 Le Mobile
Tout vaisseau, salve, drone, leurre est un **Mobile** : position, vitesse, élan propre. Le code 2D le modélise par `vers()` (vecteur relatif) ; le système 3D (`chantier/spatial3d.py`, SPATIAL3D) généralise en vecteurs 3D + quaternion d'attitude.

```
dr = v · dt ;  dv = (F/m(t)) · dt ;  m(t+dt) = m − debit · dt
elan d'impact = |v_rel| ;  energie cinetique = ½ · m · |v_rel|²
```
Rien ne freine tout seul : pousser déplace le **point de croisement**, pas le rendez-vous. Freiner = même Δv qu'accélérer.

### 2.2 Gravitation et accélération ressentie
Intégration newtonienne des corps centraux (kick-drift-kick, v < 0,01 c ; au-delà, boosts de Lorentz successifs sur la vitesse propre). Pesanteur apparente à bord :
```
g_app = −a_propre − ω×(ω×r) − α×r − 2ω×v_rel      # SPATIAL3D
```
Seuils de jeu (provisoires, SPATIAL3D) : > 0,3 g vérification du sol ; > 1,2 g mise en sécurité ; fauteuil 3 g ; caisson 8 g. Une manœuvre forte a donc un **coût humain** (§9).

### 2.3 Manœuvres et leurs coûts
| Manœuvre | Effet | Coût |
|---|---|---|
| Poussée principale | déplace le croisement | ergol, chaleur, g ressenti |
| Rétrofusées / RCS (`tuyeres_attitude` : poussée 3000, éjection 2500, couple 20000) | rotation, évasion (`manoeuvre_evasive`) | ergol, fatigue+3 |
| Gyroscopes (`gyroscopes` couple 4000 ; `gyroscopes_supra` couple 60000) | rotation sans ergol | courant |
| Mise à portée | rejoindre la portée d'une arme | ergol, temps |
| Alignement d'arme | présenter tube/tourelle/arme axiale (`monture_axiale`) | temps de rotation, `manoeuvre-4` pour l'axiale |
| Flanc exposé (`flanc` dans ORDRES) | choisir le module présenté au tir | blindage de zone, « profil » ×55 % de chances d'être touché (`espace.py._recevoir`) |
| Fuite / rupture | rompre au-delà de la portée adverse | ergol ; l'adversaire décide de poursuivre |

### 2.4 Budget de calcul du mouvement
Pas adaptatif ; les drones d'un même groupe avancent au rythme du plus lent (gain mesuré : 0,13 ms/s simulée contre 1 adversaire, 0,21 ms contre 7 — `combat-spatial.md`).

---

## 3. Détection, signatures, solution de tir

### 3.1 Les yeux du bord (catalogue `07_detection.txt`, portée contre une signature de 500)
| Appareil | Canal | Mode | Portée km | Précision | Émet | Masse | kW |
|---|---|---|---|---|---|---|---|
| `oeil_infrarouge` | thermique | passif | 42 000 | 250 | — | 120 | 4 |
| `lunette_bord` | optique | passif | 9 000 | 350 | — | 150 | 3 |
| `radar_bord` | radar | actif | 6 000 | 450 | 500 | 250 | 60 |
| `radar_veille` | radar | actif | 9 000 | 350 | 500 | 300 | 80 |
| `radar_plan` (balayage) | radar | actif | 16 000 | 550 | 450 | 500 | 150 |
| `maser` (poursuite) | radar | actif | 24 000 | 750 | 120 | 900 | 250 |
| `lidar_poursuite` | optique | actif | 9 000 | 950 | 80 | 150 | 30 |
| `polarimetre` | optique | actif | 6 000 | 900 | 80 | 180 | 35 (tri 250) |
| `radar_correle` (quantique) | radar | actif | 30 000 | 800 | 60 | 1500 | 400 (tri 200) |
| `veille_froide` (IR froid) | thermique | passif | 60 000 | 300 | — | 200 | 12 |
| `grand_oeil` (télescope) | optique | passif | 15 000 | 450 | — | 250 | 5 |
| `gonio` (écoute émissions) | émissions | passif | 80 000 | 250 | — | 60 | 5 |
| `radar_echos` (passif) | radar | passif | 6 000 | 300 | — | 80 | 6 |
| `recepteurs_disperses` | radar | passif | 14 000 | 500 | perce 850 | 400 | 20 |
| `nez_sillage` | sillage | passif | 30 000 | 250 | — | 120 | 10 |
| `oeil_neutrinos` | neutrinos | passif | 20 000 | 200 | — | 12000 | 300 |

Un passif ne donne qu'une direction ; un actif donne la distance mais s'entend. Sans servant, un appareil atteint 75 % de sa portée ; un bon lecteur la porte à 125 % ; une IA de bord les lit tous. Une personne en lit deux. Le veilleur se fatigue. Alimentation : tout passif consomme devient chaleur à bord, moitié pour un émetteur ; batterie de secours 40 kWh si le réacteur tombe (passifs des heures, radar ~30 min). Un coup au but emporte l'appareil avec la machine qui le porte.

### 3.2 Signatures et furtivité (`07_detection.txt`, familles F)
Signature = somme pondérée des canaux : thermique, radar, optique, émissions, sillage (+ neutrinos). Le **jet** se voit de loin : `force_jet(mw) = clamp(sqrt(mw / JET_REPERE))` (`veille.py`) — poussée × éjection / 2 = puissance du jet ; un ionique se voit bien moins loin qu'un chimique.

| Peinture/revêtement | radar | optique | thermique | émissions | sillage | signature | masse | kW |
|---|---|---|---|---|---|---|---|---|
| `coque_peinte` | −45 | −10 | +5 | | | −30 | 40 | 0 |
| `coque_large_bande` | −70 | −35 | +5 | | | −60 | 110 | 2 |
| `module_furtivite` (ordre global) | −50 | −30 | −40 | −70 | −40 | **−120** | 900 | 60 |
| `ecran_froid` | | | −45 | | | −80 | 260 | 25 |
| `volets_radiateurs` / `cardans_radiateurs` | | | −15 / −20 | | | −10 / −20 | 80 / 130 | 1 / 4 |
| `tuyere_diluee` | | | −10 | | −60 | −20 | 150 | 5 |
| `antennes_muettes` | | | | −60 | | −15 | 20 | 1 |
| `manteau_metamateriaux` | −55 | −20 | | | | −40 | 180 | 6 |
| `cage_neutrinos` (réacteur éteint, `demarrage_froid`) | | | −25 | | | −30 (neutrinos −90) | 300 | 0 |
| `silence` (mode silence, `silence_total`) | | | | | | −120, −350 vs missiles/faisceaux | 60 | 5 |

Pousser, éclairer ou tirer augmente brutalement la signature — un sosie ne vaut que dans le silence. Le **champ mimétique** (`champ_mimetique`, palier 4) permet d'être, pour tout instrument, un *autre* vaisseau ; la **signature mouvante** (`signature_mouvante`, palier 4) fait changer le vaisseau de visage pour que l'IA adverse n'ait plus rien à apprendre.

### 3.3 Solution de tir et tir
Formules du code (`veille.py`) :
```
solution(vues, parallaxe)  # vues = [(chance 0..1, precision/1000, actif)]
  passif plafonne sans distance ; actif ou parallaxe (deux yeux écartés, ex. drones
  éclaireurs à 20 % de la distance de côté) l'amènent au-delà ; passifs seuls plafonnent à 65 %
viser(sol) = TIR_FLOU + (TIR_NET − TIR_FLOU) · sol/1000     # modificateur de tir, ~0,8 à 1,2
percer(gene, distance) = gene · d² / (d² + PERCEE²)          # le bruit se perçoit de près ; à 3 000 km il n'en reste que la moitié
```
La solution de tir σ multiplie la chance de nos missiles et tourelles. Un missile non guidé perd ce bénéfice (il n'a que son nez : `viser = 600` pour les non-guidés, `viser(solution)` pour les guidés — `espace.py._impact`). Brouillage adverse : `BROUILLAGES[mode]["impact"]` réduit la chance d'impact chez nous.

### 3.4 Leurres et contre-mesures de détection (`regards.py`, `07_detection.txt`)
| Leurre | Niveau | Nombre | vs missile | vs faisceau | vs essaim | masse | kW |
|---|---|---|---|---|---|---|---|
| `leurres` (actifs, `leurres_actifs`) | simple | 4 | 450 | 100 | 300 | 120 | 10 |
| `leurres_mesures` (`leurres_calibres`) | calibré | 4 | 550 | 200 | 400 | 160 | 12 |
| `leurres_acteurs` (`leurres_algorithmes`) | algorithme | 5 | 620 | 300 | 450 | 200 | 25 |
| `leurres_changeants` (`signature_mouvante`) | mouvant | 6 | 700 | 400 | 500 | 260 | 45 |
| `trouble_munitions` (`contre_autodirecteur`) | — | — | 500 | — | 350 (brouillage 60) | 90 | 40 |
| Feux / paillettes (40 s, ×1,7) | thermique / radar | 1 | selon tête | | | 1 leurre | |
| Sosie (`sosie`, `leurres_actifs`) | faux vaisseau | 1 tube + 1 vrai missile, 15 min | imite un vaisseau froid | | | | |
| `banc_signature`, `calculateur_leurres`, `trieur_echos`, `maitre_leurres`, `detecteur_humain` | postes/operators | | | | | | |

La **fabrication** des leurres dépend de l'atelier et des technologies ; les stocks sont finis. L'IA adverse de tri (`discrimination_ia`, `trieur_echos`, `polarimetrie`) désigne le vrai quand le faux se trompe. Alerte d'illumination (`alerte_illumination`, `sirene_illumination`, `detecteur_poche`) : savoir que l'on vous vise, et d'où.

---

## 4. Armes

### 4.1 Conversion catalogue → bataille (`arsenal.py`)
Le catalogue parle en kW et points ; la bataille en millièmes de vaisseau :
```
DEGATS = 0,35   # millièmes de vaisseau par point de dégâts d'arme pointée
MISSILE = 0,62  # idem pour une tête de missile
CHAUFFE = 0,45  # millièmes de chaleur par kW, en 2 minutes de tir continu
PLACE = 7000 kg par tuile de tourelle (une arme plus lourde en prend plusieurs)
```
Chaque famille vise quelque chose (`COULEURS`) : `coque`, `modules` (un module), `electronique` (sourd et lent, pas mort), `equipage` (rayonnement). ARRETE = ce que vaut chaque famille contre un missile, sur 1000 : canon 330, grenaille 300, laser 420, micro-ondes 250, guidé 150, rail 150, particules 100, neutre 100.

### 4.2 Canons et faisceaux montés à bord (`05_combat.txt`, `08_armes.txt`)
| Arme | famille | dégâts | portée km | cadence | munitions | chaleur | masse | kW | places |
|---|---|---|---|---|---|---|---|---|---|
| `canon_court` | canon | 90 | 300 | 30 | 600 | 20 | 250 | 10 | 1 |
| `canon_rail` | rail | 260 | 6 000 | 6 | 120 | 60 | 1400 | 300 | 1 |
| `canon_relativiste` (politique) | rail | 900 | 60 000 | 1 | 12 | 400 | 40000 | 4000 | bs |
| `canon_gauss` | canon | 50 | 800 | 60 | 2400 | 60 | 500 | 60 | 1 |
| `canon_grenaille` | grenaille | 130 | 1 200 | 8 | 80 | 30 | 600 | 80 | 1 |
| `canon_obus_guides` | guidé | 220 | 9 000 | 4 | 60 | 60 | 1700 | 320 | 2 |
| `canon_axial` | rail | 780 | 14 000 | 2 | 60 | 300 | 26000 | 3500 | bs |
| `canon_plasma` | plasma | 420 | 1 500 | 4 | 0 | 350 | 1800 | 450 | 2 |
| `laser_lourd` | laser | 260 | 9 000 | 6 | 0 | 500 | 6000 | 1500 | bs |
| `laser_uv` | laser | 240 | 18 000 | 6 | 0 | 520 | 6500 | 1700 | bs |
| `laser_x` (rayons X) | laser | 520 | 30 000 | 3 | 0 | 700 | 15000 | 3000 | bs |
| `laser_uv_leger` (drone) | laser | 90 | 4 000 | 8 | 0 | 150 | 400 | 190 | 1 |
| `canon_micro_ondes` | micro-ondes (brouillage 80) | 150 | 7 000 | 4 | 0 | 180 | 1100 | 350 | 1 |
| `lance_ions` | particules | 620 | 26 000 | 2 | 0 | 700 | 20000 | 3800 | bs |
| `faisceau_ions` | particules | 200 | 12 000 | 4 | 0 | 250 | 2500 | 500 | 2 |
| `faisceau_neutre` (muons) | neutre | 340 | 9 000 | 3 | 0 | 400 | 9000 | 1200 | bs |
| `canon_muons_bord` | faisceau muons | 120 | 15 000 | 3 | 0 | 600 | 18000 | 3600 | bs |
| `harpon` (abordage) | prise | 40 | 20 | 1 | 6 | 5 | 300 | 10 | db |

Portée laser/faisceau de référence : `PORTEE_LASER = 9000` km dans le combat par tableaux. Chance de toucher (`espace.py._toucher`) :
```
chance_toucher(fiche, distance, vitesse_travers, esquive, gene)
  esquive = min(1, acc_cible · 1000/30)          # la cible qui accélère est dure à toucher
  × (500 + aisance_opérateur/2)/1000            # compétence du poste de tir
  × pointage × viser(solution)/1000
```
Un canon frappe plus fort en se croisant : `elan_obus = ((v_obus + v_rapprochement)/v_obus)²`, borné [0,25 ; 2,0]. Un laser n'y gagne rien.

### 4.3 Missiles : profils de série et composants (`arsenal.py` SERIE, `08_armes.txt`, `missiles.py`)
Profils de série : `penetrant` (acc 0,5 km/s², dv 45, dégâts 200, thermique), `leurre` (porte-échos, 4 faux), `brouilleur` (gene 180, techno `brouillage_cible`), `sosie` (faux vaisseau, acc 0,02, dv 4, part seul de son tube).

**Formule de l'élan** (`elan_missile`) : la moitié des dégâts vient de la charge, l'autre de la masse sèche × carré de la vitesse d'arrivée ; au-delà du double, le missile traverse sans donner plus :
```
elan_missile(m, v) = min(2, 0,5 + 0,5 · (m_sec/300) · (v/45)²)   pour les têtes « contact » (missile, percant)
```
Les têtes non-contact (rayonnement, impulsion…) ne dépendent pas de l'élan. Référence : 300 kg à 45 km/s.

**Missiles du catalogue** (chercheur, vue, dégâts, portée, munitions, masse, politique) : `missile_leger` (thermique, 300/20 000, 4, 600 kg), `missile_lourd` (thermique+radar, 650/90 000, 2, 3500 kg), `missile_chaleur` (IR, 300/15 000), `missile_radar` (radar actif, 320/25 000), `missile_silence` (antiradar, suit vos émissions, 350/30 000, vue 3000), `missile_multimode` (thermique+radar+optique, tri 500, 380/30 000), `missile_grappe` (3 têtes, 420), `missile_fantomes` (4 leurres, 320), `missile_tenace` (2 passes, tri 250, 360/28 000), `missile_ombre` (furtif 600, 340/20 000), `torpille_fission/fusion/rayonnement/laser` (politique nucléaire, 600–980, 30 000–40 000), `charge_antimatiere` (politique, 1000/90 000), `module_frappe` (tir sur module désigné, radar+optique, 380/20 000), `bombe_impulsion` (tête EMP, radar, 500/8 000), `charge_intrusion` (intrusion physique, 80/50, brouillage 350), `mines` (orbite, 450, portée 200), `essaim_munitions` (100 rôdeurs, 120/5 000).

**Assemblage à quai** (`missiles.py`, `munition_modulaire`) : un corps (`corps_court` 5 places/60 t, `corps_long` 9/140, `corps_de_torpille` 14/320), un moteur, une charge, au moins un nez, plus ce qui tient (`PIECES_MAX = 20`, `MODELES_MAX = 12`). La table à dessin donne aussitôt accélération, réserve de vitesse, dégâts, prix. `acc = VOL·a·G/1000`, `dv = VOL·réserve`, éjection du moteur. Jets de gaz froid : doublent l'écart d'un missile éteint et accélèrent le retournement (`TOURNER`, 24 s). Un dessin se charge en soute contre supplément, repris à moitié prix.

### 4.4 Salves : départs, guidage, saturation (`espace.py` Salve)
- Départs : **sprint** et **croisière** (largués puis allumés), **tir direct** (chaud, cible à < 20° de la proue ou `affut_missiles` lanceur orientable), **à froid** (rien ne s'allume avant l'ordre).
- Un missile éteint peut s'écarter **une fois** d'un souffle de gaz froid ; allumé loin, il prend la défense de côté/à revers (jusqu'à −50 %), repérable en deçà de 5 000 km (moins si furtif).
- **Guidage** : la salve réoriente tant qu'on la guide (canaux `SUIVIS` partagés missiles-ennemis-neutre) ; son élan ne change pas, il lui faut du Δv de réserve. Sans guide : autodestruction 60 s après l'impact prévu (minuterie 10–900 s). But disparu → elle passe à la cible du bord ; plus de guide → destruction.
- **Saturation** : pour chaque missile, dans l'ordre d'arrivée : test de tête (`_tete`), puis chance = `chance_salve × viser(solution) × (1 − leurre) × nez(sig)` ; les têtes multiples (`tetes`) lancent plusieurs essais ; `passes` (seconde chance) relancent le test. Côté défense : leurres, antimissiles (`_lancer_contres`), tir rapproché, puis impact (`_recevoir`).

### 4.5 Effets non strictement cinétiques
| Effet | Support | Effet | Défense |
|---|---|---|---|
| EMP | `bombe_impulsion` (tête), `cage_durcie` adverse = durcissement | griller circuits sans percer la coque (`impulsion_electromagnetique`, brouillage+14) | `durcissement` (cage de Faraday, brouilleur 600), `redondance`, `cage_durcie` objet |
| Micro-ondes | `canon_micro_ondes`, `brouilleur_actif` | use les boucliers, endort l'électronique, coque intacte | idem |
| Viral informatique | `charge_intrusion`, `cyber_autonome`, `intrusion_materielle` | attaque les systèmes, drones, IA | salle isolée, pots de miel, garde numérique (§8) |
| Chimique / biologique | charges dédiées, abordage | équipage, air, combinaisons | scaphandres, sas/quarantaine, vaccins, infirmerie |
| Rayonnement | `torpille_rayonnement` | équipage meurt, vaisseau reste | blindage gamma |

Ces effets visent `electronique` ou `equipage` plutôt que la coque, et se lisent ensuite dans le mode Vaisseau.

---

## 5. Défense en couches

Ordre d'interception d'une salve adverse (`espace.py._defendre`, `combat-spatial.md`) :
```
1. Brouillage / faux échos / sosie / champ mimétique   (tromper capteurs et conduite de tir)
2. Leurres (tableau §3.4) + drone en leurre + trouble_munitions
3. Antimissiles : contre_missile (dégâts 250/8 000, 16 munitions, vs missile 700),
   intercepteur_lointain (700/60 000, vs missile 850), mines veilles (champ_mines)
4. Tir rapproché : canon_ponctuel (vs missile 550, essaim 600, portée 300),
   laser_ponctuel (vs missile 650, portée 2 000), garde_essaim (se jette devant),
   rideau_grenaille, defense_autonome, micro_ondes_garde (vs essaim 750)
5. Boucliers : voile_magnetique_defense (brouilleur 600, cinétique 150),
   voile_plasma (faisceau 500, essaim 400, missile 200)
6. Blindage : blindage_explosif (cyn 500, missile 250), ecran (cyn 350),
   miroirs_adaptatifs (faisceau 650, sauf rayons X), nuage ablatif (faisceau 550, 2 min),
   blindage réactif, blindage gradué, plaques 10–200 mm
7. Durcissement : cage_faraday (brouilleur 600, protection 250 vs EMP)
```
Chaque couche a un **coût** (énergie, chaleur, munitions, stocks) et un **seuil de saturation** : au-delà, des leakers passent. Le bouclier magnétique dévie plasma et particules chargées, laisse passer lasers, missiles, débris neutres, et **gêne nos capteurs** (capteurs−5, bouclier+12). Tourner le vaisseau choisit le flanc exposé (`flanc`, module désigné, sinon module aléatoire ; posture « profil » = ×55 % de chances d'être touché).

---

## 6. Drones : petits vaisseaux semi-autonomes (`escadrille.py`, catalogues C/D)

### 6.1 Anatomie d'un drone (composants `08_armes.txt` / `05_combat.txt`)
Châssis : `chassis_troncons` (1400 t, charge 13000, blindage 130), `chassis_porteur` (5000/70000/260), `chassis_ligne` (11000/160000/420). Composants : `point_emport`, `soute_emport`, `berceau_drones` (4 places, mene 4), `affut_tourelle`, `affut_axial`, conduites (`conduite_assistee` ia 250, `conduite_surveillee` ia 400 + veto, `conduite_reseau` réseau de tir partagé), `banc_recharge`, `rail_caissons`, `gyroscopes`, `tuyeres_attitude`, `cabine_pilote` (ia 600, g_max 9, protection 500), `meneur` (mene 20), `berceau_leurres` (6 leurres), `bras_capture`, `relais_drone` (liaison 500), `perche_ravitaillement`, `outils_mineurs`, `trousse_secours_drone`, `voix_affranchie` (peut refuser un ordre, `drones_affranchis`), `faux_visage` (usurpation d'identité). Munitions embarquables : `missile_grappe`, `missile_fantomes`, etc. via `enregistrer`/`inscrire`.

### 6.2 Missions et pertes (`combat.py` MISSIONS)
| Mission | Perte par drone et par pas |
|---|---|
| `bord` (à bord) | 0 |
| `eclairage` | 40 |
| `brouillage` | 60 |
| `leurre` | 60 |
| `interception` | 80 |
| `attaque` | 200 |

### 6.3 Groupes et déploiement
Jusqu'à 4 groupes (A–D), chacun : mission, place, élan, rythme du plus lent. **Séparer** partout (même place, même élan) ; **réunir** au hangar ou < 50 km et < 0,5 km/s. Éclaireurs à 20 % de la distance de côté (parallaxe) ; deux groupes prennent chacun un côté. L'officier des drones (ou l'IA) sépare de lui-même yeux vs armés ; à partir de 4 drones, moitié escorte / moitié frappe. **Liaison coupée** : conduite réglée d'avance ; un intrus prend les drones de série un groupe à la fois, le plus proche. Réserve de Δv : partir/arrêter/rentrer comptent triple — un groupe ne dépense pas plus du tiers de sa réserve en vitesse. Déploiement : **inerte** (posé à froid), **préprogrammé** (mission enregistrée), **direct** (guidage temps réel, `poste_pilotes` téléopération). En route, un drone agit à quelques centaines de km du bord.

---

## 7. Postes, pupitres, conduite de tir et IA

### 7.1 Pupitres et servants
Chaque système a son pupitre, tenu par un officier, ou confié à l'IA (`confier`, `delegue`, `affecter` dans `espace.py`). Valeurs de repli du code : poste de tir en marche = armes à 1000 ; sans poste, la passerelle reprend à 650 (missiles, antimissiles, tourelles) ; sans passerelle, plus rien ne tire (`docs/armurerie.md`). Le poste des drones suit la même règle.

Pseudo-code de la chaîne de décision :
```
pour chaque pupitre k:
  proposition = officiers[k].proposer()  ou  ia.proposer(k)  si confie a l'IA
  si mode[k] == "valider":  attendre validation du capitaine (delai reflexion[k])
  si mode[k] == "officier": appliquer directement, le capitaine peut forcer/refuser
  si poste tombe (operateur blesse < 300 sante, ou mort): relever
      nouveau = max(libres, key=efficacite(u, competence[k]))
      reflexion[k] = t + 40        # la releve prend 40 secondes
      si mode etait "officier" et releve non officier: mode -> "valider" (le capitaine reprend)
```

### 7.2 Conduites de tir embarquées (objets `conduite_*`, `objets/armes.py` MEDIATIONS)
```
conduite(sues, ia, titres) = max(n dans MEDIATIONS
    si technos(n) ⊆ sues et ia(n) <= ia_bord et regime(n) dans titres)
```
Niveaux : aucune → assistée (`conduite_tir_assistee`, la machine calcule, on appuie) → sous veto (`conduite_surveillee`, `tir_surveille` : elle tire sauf si on dit non à temps ; pupitre `veto` : 3 secondes pour dire non) → réseau (`conduite_reseau`, `reseau_tir` : l'un voit, l'autre tire, un troisième encaisse — mais piratage−5). Le tir sans personne exige un **titre** (régime politique) pour les armes nucléaires/antimatière.

### 7.3 L'IA de bord : un module avec quatre traits (`combat.py` IAS)
| IA | competence | franche | comportement |
|---|---|---|---|
| `aucune` | 0 | oui | rien à pirater, on calcule soi-même |
| `militaire` | 850 | oui | excellentes salves, pousse à l'affrontement |
| `fret` (civile) | 500 | oui | prudente, faible au tir |
| `faction` (offerte) | 950 | **non** | très complète, mais à qui obéit-elle ? (`RAISON_FACTION`: auteur, mobile, occasion, calcul) |

L'IA s'achète, s'use, se pirate, a une origine. Chambre de l'IA (`chambre_ia`, `arret_ia` levier rouge, `boite_ia` coffret noir scellé, `parloir_ia` pour lui demander pourquoi). L'aide reçue dépend de l'IA installée : prévisions, ordres proposés (`_conseiller`, `_conseiller_salve`, `_conseiller_a_plusieurs`), lecture de tous les capteurs tant qu'elle répond. Une IA piratée travaille contre nous ; un vaisseau habité ne se pirate jamais entièrement (C-D10) : `arret_ia` + coupe des réseaux + commandes tenues par des humains.

### 7.4 Cybercombattants (`combat.py` CYBERS)
| Cyber | force | effet |
|---|---|---|
| `aucun` | 0 | liaisons non défendues |
| `hacker` | 130 | protège drones et IA, ou gêne l'adversaire |
| `equipe_rouge` | 280 | peut retourner un vaisseau sans équipage |

`BROUILLE = 400` : seuil de piratage à partir duquel l'adversaire est gêné. `PIRATAGES`: protéger / attaquer / rien. Perte de drones par pas selon mission (§6.2).

---

## 8. Guerre électronique et piratage

### 8.1 Modèle de pression d'intrusion
Chaque adversaire a `intrusion` (pression sur nos liaisons, par pas) et `piratable` (contrôle maximal prenable, ECHELLE=1000 pour les drones). Nos cybers appliquent leur `force` en défense ou en attaque. Pseudo-code par pas :
```
pression_adverse = adversaire.intrusion                 # ex. chasseur 270, corsaire 200, pirate 120
resistance = cyber_defense.force + qualite_firewall + bonus_salle_isolee + bonus_cage_durcie
si piratage reussi (pression > resistance cumulée):
    cible = choisir_cible(niveau)                          # §8.2
    appliquer_effet_intrusion(cible)
    si adversaire.piratable == ECHELLE et controle >= piratable: vaisseau retourne (drones/IA)
    sinon (habite): reprise possible par humain (arret_ia, coupe reseau)
perte_drones = somme(MISSIONS[m].perte pour drones en mission m) si liaisons non protegees
```
Contre-intrusion (`retour_envoyeur`) : remonter le fil jusqu'à la source, nommer le coupable (`analyste_attaque`, empreinte). Pots de miel (`pieges_numeriques`) : l'intrus croit avoir réussi, on prend son empreinte. `banc_failles` : publier ou garder la faille. `agent_double` : un logiciel qui fait travailler un drone adverse pour nous.

### 8.2 Matrice des cibles, du marginal au critique
| Niveau | Cibles concrètes (objets/postes) | Effet mécanique |
|---|---|---|
| Marginal | lumières, `pieges_numeriques`, capteurs secondaires, `brouilleur_poche` | bruit, empreinte, fausses pistes |
| Opérationnel | `poste_brouillage`, `poste_leurres`, conduites de drones, `relais_drone` | défense/attaque dégradées, salves retardées |
| Critique | `central_detection`, `salle_tir`, `poste:hacker`, soute à munitions, `salle_isolee` (cible de choix), réacteurs | faux contacts à l'écran (`capteur piraté à l'escale`), ordres transmis avec retard, salves maigres, surchauffe |
| Décisif | passerelle, IA de bord (`chambre_ia`), `reseau_tir` partagé | le vaisseau passe sous contrôle adverse — sauf part tenue par des humains (C-D10) |

Protections : `salle_isolee` (aucun câble, piratage+15), `ligne_analogique`, `cage_durcie` (survit à l'EMP), `garde_numerique` (IA qui ne garde qu'une porte, intrusion 650), `saut_frequence` (`defense_mobile`, intrusion 350), `coupe_circuit` (plutôt sourd que retourné, autonomie 2), copies pirates (−25 % résistance au piratage par porte, max −50 %).

### 8.3 Armes cyber embarquées
`charge_intrusion` (se colle à la coque, « tape à la porte », brouillage 350, portée 50 km), `brouilleur_actif` (coupe la parole aux drones d'en face, brouillage 300), `aveugleur` (laser aveuglant, `brouillage_capteurs_laser`), `cyber_autonome` (agents d'attaque lancés au départ, agissent quand le délai vous interdit d'agir). Défense laser de ciblage : `brouillage_capteurs_laser` aveugle les yeux adverses avant le premier tir.

---

## 9. Dégâts, équipage, stress, médecine

### 9.1 Effets d'un coup (`espace.py` `_effets`, `_subir`)
```
effets(famille, degats, bouclier, blindage, ...) = {
  "coque": ..., "modules": ..., "electronique": ..., "equipage": ...}
_subir(e, module, cause, force):
  physique = (e.coque + e.modules) * force        -> _abimer(module, physique)   # etat 0..1000, reseaux, incendie
  si e.electronique: _abimer("com", ...)            # la coque reste, le vaisseau devient sourd
  si e.equipage: chaque vivant du bord perd e.equipage/3 en sante
```
Un impact choisit le module : `flanc` désigné (650/1000) ou module aléatoire parmi les exposés. Dégâts annexes (`_degats_annexes`) : radiateur arraché (−300 si sortis, −150 sinon, si radiateurs non rentrés), monture de tourelle endommagée (−500 état), personne touchée : `sante -= 150 + gravite(0..500)`, mort à 0.

### 9.2 Conséquences sur les postes
Si l'occupant d'un pupitre passe sous 300 de santé, il est remplacé (`releve`, §7.1) et le pupitre repasse en mode « valider » si la relève n'est pas officier. Deux officiers en conflit → ordres transmis avec retard (`regles.md` §5).

### 9.3 Équipage : efficacité, stress, cas limites
```
efficacite(personne) = competence × capacite_moment
  capacite_moment = min(sante, fatigue, eau, oxygene, moral)   # le pire facteur borne
  stress_combat: attention et reaction reduites, reflexion allongee
```
Besoins non satisfaits → décisions pèsees → corps abîmé. Attentes (paie, repos, sécurité, vérité) : promesse datée, tenue/rompue → confiance. Cas limites : brèche + manœuvre à haut g, perte d'air (tenues EVA 8 h, vestiaire 2 h), surchauffe > 100 → machines usent 20 points/1000 par heure. Blessure = (endroit, gravité, évolution : saignement, brûlure, fracture, infection) ; soin = soignant présent + temps + doses ; patient conscient peut refuser. Triage (`poste_triage`, `triage_combat`) : sauver le plus de monde, pas tout le monde. Post-combat, blessures, morts, stocks vides et rancunes restent.

### 9.4 Spécialistes du combat (objets `05_combat.txt`, type P)
`tireur_laser` (energie_tir+8 tir+4), `artilleur` (tir+7), `brouilleur_humain` (brouillage+10 leurres+6), `pilote_drones` (manoeuvre+4 tir+4, mène 12 drones, garde le dernier mot), `mecano_drones`, `negociant_failles` (piratage+8), `analyste_attaque` (piratage+7 temoignage+3), `secouriste_espace` (appuis+4 soin+4), `sapeur` (abordage, securite+5), `gardien_charge`, `artificier`, `dessinateur_drones`. Leurs traits modifient directement les formules (ex. aisance du poste de tir dans `chance_toucher`).

---

## 10. Ressources en combat

- **Munitions** : `vie["munitions"]` — missiles, antimissiles, leurres ; consommés pour de bon, rachetés à quai (`munitions`, `munitions plein`, `munitions missiles 6`). Place donnée par les tuiles : `lance_missiles` 12, `antimissile` 8, `lance-leurres` 4, soute 12+12+4. Lanceur détruit = munitions perdues. Ravitaillement de camp = moitié prix.
- **Ergols** : chaque moteur a son réservoir et son ergol (`docs/propulsions.md`) ; `dv = VOL·réserve`. Sprint vs croisière, réserve de fuite : choix tactique réel.
- **Énergie/chaleur** : réacteur alimente armes, bouclier, brouilleurs ; chaleur à évacuer par radiateurs ; `CHAUFFE = 0,45` par kW en 2 min de tir. Radiateurs insuffisants → armes et réacteur bridés → machines qui s'usent. Batterie 40 kWh de secours. Surtension si une source lâche d'un coup.
- **Assistance IA** : l'IA consomme courant et chaleur comme tout module.

---

## 11. Multi-vaisseaux, convoi, abordage

### 11.1 Profils d'adversaires (`combat.py` ADVERSAIRES)
| Adversaire | defense (missiles/salve) | esquive | degats | avance | rupture | piratable | intrusion | texte |
|---|---|---|---|---|---|---|---|---|
| chasseur | 4 | 800 | 170 | 1 | 0 | 1000 | 270 | sans équipage : plus vif, ne négocie pas, entièrement piratable |
| corsaire | 3 | 1000 | 100 | 0 | 400 | 500 | 200 | habité, rare : renonce/negocie, reprend la main si piraté |
| drones | 2 | 800 | 170 | 1 | 0 | 1000 | 270 | vise aussi ceux que vous escortez |
| pirate | 3 (+1/salve) | 1000 | 110 | 0 | 500 | 500 | 120 | se rend si salves mesurées |
| barrage | 5 (+2/salve) | 850 | 110 | 1 | 0 | 1000 | 270 | ligne de drones qui ferme un port |

Fréquence de rencontre (`rencontre`) : 1 trajet sur 50 en paix, 1 sur 3 en guerre ouverte ; 1 sur 8 habité.

### 11.2 Bataille à plusieurs vaisseaux (`adversaires.py`, `combat-spatial.md`)
Jusqu'à 8 adversaires E–L, chacun un vrai vaisseau (place, élan, tubes, chaleur, yeux, leurres, connaissance de nous). Ils se parlent (partage de capteurs, triangulation) ; leur défense se recouvre (contre-missiles croisés) ; un **suiveur** (1 tube, 4 missiles, 1 canon, 60 t) obéit à son meneur. **Cible du bord** : repère commun, changeable d'un ordre ; une salve/tourelle/groupe/manœuvre peut avoir la sienne. Salve en vol réorientable. L'officier de tir vise le plus proche/entamé/meneur ; l'officier de manœuvre s'écarte de celui dont on passera le plus près. Le convoi = vrais cargos à 100–200 km ; une salve vise un cargo ou un vaisseau.

### 11.3 Abordage réel et simulé (`abordage.py`, `assaut.py`, `section.py`)
Pas d'une minute, compartiment par compartiment, sur le plan 3D. Constantes : `DUREE = 14` min avant que leur navette ne puisse plus rentrer, `PV = 2` coups pour arrêter un automate, `TIR_AUTOMATE = 300`, `ABRI = 600` (chances contre équipe retranchée), `DECOUPE = 2` min pour ouvrir une porte verrouillée, brouillage `hacker` 550 / `equipe_rouge` 800, `BOUCLIER = 800` (contre équipe en boucliers). Moyens : `harpon`, `bras_capture`, `tunnel` d'accostage, `charge_porte` (découpe, 10 s), `sapeur`, `armure_assaut`, `fusil_filet`, `cle_intrusion`, tourelles de coursive (filets par défaut), portes intelligentes, cellules pour prisonniers. Le vaisseau adverse peut être abordé, nous pouvons l'être ; les combats multi-vaisseaux ne ferment jamais cette possibilité.

---

## 12. Règles d'engagement et commandement

- **ROE** fixées par le capitaine : doctrines (`doctrine_retenue` riposte graduée, appuis+7 tir−2 ; `doctrine_choc` tout tirer d'abord, missiles+6 tir+6 antimissile−6 ; `doctrine_defensive` protéger le passager, antimissile+9), veto sur charges nucléaires (`veto`, `tir_surveille`), interdiction de tirer sur civils, autorisation d'intrusion offensive. Les ROE lient officiers et IA.
- **Ordres** (`ORDRES`) : missiles/antimissiles/leurres (quantités), laser, bouclier, radiateurs, flanc, réparer, drones (mission), piratage (protéger/attaquer/rien), `ia` (recopier les ordres proposés), `brut` (calcul humain), `appeler`/`rendre` (négocier/se rendre), `fin` (avancer).
- **Gestion fine** : le capitaine peut reprendre tout pupitre (`forcer`), mais paie le délai et la charge attentionnelle. Fuir, négocier, se rendre = vraies issues avec suites diplomatiques ; la chute du meneur fait cesser le feu de ses suiveurs.

---

## 13. Technologies : paliers et game changers (`technologies/donnees/20-22`)

### 13.1 Progression par palier (extraits du branche guerre)
| Palier | Technologies clés | Changement de gameplay |
|---|---|---|
| 0 | `missiles_chimiques`, `canon_rail`, `charge_fission`, `brouillage_bruit`, `leurres_thermiques`, `intrusion` | salves comptées, canons, brouillage de masse |
| 1 | `laser_combat`, `guidage_autonome`, `salve_coordonnee`, `antimissile`, `tir_rapproche`, `brouillage_cible`, `echo_fantome`, `piege_numerique`, `durcissement`, `alerte_illumination`, `autodirecteur_*`, `monture_tourelle`, `lanceurs_caisson`, `munition_modulaire`, `munitions_atelier`, `armes_non_letales`, `harpon`, `bouclier`(2), doctrines | conduites de tir, salves coordonnées, défense en couches, hack de base |
| 2 | `faisceau_particules`, `canon_plasma`, `missile_antimissile`→`missile_antiradar`, `contre_autodirecteur`, `obus_guides`, `tetes_multiples`, `aides_penetration`, `guidage_terminal`, `tir_surveille`, `recharge_rapide`, `monture_axiale`, `micro_ondes_combat`, `impulsion_electromagnetique`, `usurpation_identite`, `deception_tactique`, `silence_total`, `retour_envoyeur`, `intrusion_materielle`, `bouclier_module`, `miroirs_adaptatifs`, `ecran_debris`, `nuage_ablatif`, `defense_laser_ponctuelle`, `essaim_garde`, `manoeuvre_evasive`, `triage_combat`, `redondance`, `detection_precoce`, `peinture_absorbante`, `revetement_large_bande`, `blindage_en_ombre`, `frappe_module` | faisceaux, EMP, leurres intelligents, furtivité, médecine de combat |
| 3 | `faisceau_neutre`, `laser_ultraviolet`, `missile_fusion_etage`, `lentille_plasma`, `seconde_passe`, `missile_discret`, `lance_particules`, `reseau_tir`, `tete_laser`, `drones_chasseurs_libres`, `cyber_autonome`, `champ_mimetique`(4), `magnetosphere_artificielle`, `bouclier_plasma`(4), `module_furtif`, `essaims`, `survivabilite` | **game changers** : voir §13.2 |
| 4–5 | `laser_rayons_x`, `projectiles_relativistes`, `canon_muons`, `interception_relativiste`, `brouilleur_quantique`, `signature_mouvante`, `arme_antimatiere` | **game changers majeurs** |

### 13.2 Game changers (au sens propre : changent les règles, pas les chiffres)
- `faisceau_neutre` : traverse le bouclier magnétique comme s'il n'existait pas → les vaisseaux protégés ne le sont plus.
- `canon_muons` : traverse bouclier et blindage, n'abîme que l'intérieur → l'épaisseur ne protège plus.
- `laser_rayons_x` : aucun miroir ne l'arrête → génération de blindages obsolète.
- `projectiles_relativistes` : un seul coup, visible 1 s avant l'impact → les planètes deviennent des cibles.
- `arme_antimatiere` : arme que l'on espère ne jamais monter (missiles+40, appuis−20).
- `champ_mimetique` / `signature_mouvante` : être un autre vaisseau pour tout instrument → seul un œil humain à un hublot tranche ; on renonce à compter les vaisseaux.
- `cyber_autonome` : virus qui agissent quand le délai interdit d'agir ; `drones_chasseurs_libres` : la défense tire avant qu'on le demande (tuer sans que personne l'ait voulu).
- `interception_relativiste` : arrêter ce qu'on voit à peine → les planètes respirent de nouveau.
- `tete_laser` : la bombe éclate au loin, sa lumière finit le trajet → l'antimissile arrive toujours trop tard.

Chaque game changer a sa contre-technologie (ex. `brouilleur_quantique` : impossible à lire mais facile à couper ; `discrimination_ia` contre les leurres ; `durcissement` contre l'EMP).

---

## 14. Budget de calcul (CPU seul, pas de GPU)

Mesures existantes (`combat-spatial.md`) : 0,13 ms/s simulée contre 1 adversaire, 0,21 ms contre 7 ; 12 tubes, 8 drones, jusqu'à 117 missiles en vol ; tableau de la page ~0,8 ms. Règles du noyau universel appliquées : pas adaptatif, groupes de drones au rythme du plus lent, structures parcimonieuses, calculs par lots, coût borné et mesurable par pas. Le système proposé ne rajoute aucun calcul par seconde simulée hors ces enveloppes : tout nouveau traitement (ex. hack) tourne par pas de combat, pas en continu.

---

## 15. Glossaire

| Terme | Définition |
|---|---|
| Mobile | tout objet en mouvement propre (vaisseau, salve, drone, leurre) |
| Salve | ensemble de missiles tirés ensemble, réorientables tant que guidées |
| Élan | quantité de mouvement propre ; un missile le garde après largage |
| Solution de tir σ | connaissance de la cible (0–1000) ; `viser(σ)` multiplie la chance de toucher |
| Signature | émissions thermiques/radar/optique/émissions/sillage d'un vaisseau |
| Leurre / sosie | contre-mesure éjectée / faux vaisseau imitant un vaisseau froid |
| ARRETE | efficacité d'une famille d'arme contre un missile, /1000 |
| Leaker | missile ayant traversé toutes les couches de défense |
| Suiveur | petit vaisseau sans équipage obéissant à un meneur (60 t) |
| Conduite de tir | système embarqué qui calcule/exécute le tir (assistée, veto, réseau) |
| Pupitre / poste | interface d'un système tenue par un officier ou l'IA |
| ROE | règles d'engagement fixées par le capitaine |
| Game changer | technologie qui change la nature du combat |
| Passerelle | repli à 650/1000 des armes si le poste de tir tombe |

---

## 16. Graphes et pseudo-code technique

### 16.1 Boucle principale
```mermaid
graphe
  A[Début du pas t, pas=choisir_pas(contexte)] --> B[appliquer ordres en file (t_application<=t)]
  B --> C[avancer_cinematique(pas): dr=v.dt, dv=F/m.dt, gravitation, g_app]
  C --> D[veille: solution(vues, parallaxe), signature, brouillage percer()]
  D --> E[salves en vol: voler(cible), reorienter, minuterie, autodestruction]
  D --> F[armes pretes: _tirer selon ORDRES, ROE, conduites]
  E --> G[_impact/_recevoir: leurres, antimissiles, tir rapproche, puis _subir]
  F --> G
  G --> H[_degats_annexes: radiateur, monture, blesse, relever poste]
  H --> I{evenement(t) ou demande_joueur ?}
  I -->|oui| J[PAUSE(t): programmer ordres bornes, delai_poste]
  J --> K[reprendre a t]
  I -->|non| K
  K --> L{combat fini ?}
  L -->|non| A
  L -->|oui| M[ecrire consequences dans Partie: modules, sante, stocks, munitions]
```

### 16.2 Impact d'une salve chez nous (d'après `espace.py._recevoir`)
```
_recevoir(salve s, vrais, elan):
  chance = chances().impact
         × (55 si posture=="profil" sinon 100)/100
         × BROUILLAGES[brouillage_mode].impact/ECHELLE  si brouiller
         × viser(solution_lui)/ECHELLE
  pour chaque missile k (repete tetes[k] fois):
    si reussit(leurre(k), "leurre") ou drone_leurre: continue
    si non reussit(chance × nez(k, sig)/ECHELLE, "impact") pour chaque passe: continue
    touches += 1
    module = ordres["flanc"] si reussit(650) sinon modules_exposes[aleatoire]
    _subir(effets(famille, degats × elan_missile(m,elan)/MISSILE, 0, 200 si bouclier, 0, MISSILE),
           module, "Impact", lui.impact/200)
    _degats_annexes(s.id, i)
```

### 16.3 Défense d'une salve adverse
```
_defendre():
  pour chaque salve s en approche, ordre d'arrivee:
    pour chaque missile:
      couche 1: brouillage/faux echos -> chance -= BROUILLAGES[mode]
      couche 2: leurre disponible ? test ECM/ECCM -> detourne
      couche 3: antimissile disponible ? _abattre(s, chance_contre)
      couche 4: tir rapproche (canon_ponctuel/laser_ponctuel) -> ARRETE[famille] vs missile
      sinon: LEAKER -> _recevoir
```

### 16.4 Programmation des ordres en pause
```
ORDRE(pupitre, cle, valeur, t_application):
  delai = delai_base(pupitre) × (1 + stress(operateur)) × (1000-etat_module)/1000
  si t_application < t_courant + delai: REFUSE ("le poste n'aura pas le temps")
  sinon: file[pupitre].append((t_application, cle, valeur))
  # jamais d'ordre instantane: t_application >= t_courant + delai toujours
```

### 16.5 Piratage par pas
```
par pas:
  pression += adversaire.intrusion
  resistance = cyber.force + firewall + bonus protections materielles
  si pression > resistance:
    cible = matrice_cibles[niveau_atteint]
    appliquer(cible)                      # §8.2
    niveau_atteint += 1 si reussite
  perte_drones = Σ MISSIONS[mission].perte si piratage == "attaquer" non couvert
```

---

*Annexes vivantes : catalogues dans `objets/donnees/` (armes, détection, combat) et `technologies/donnees/` (branches 20–22) ; code dans `vaisseau/` (espace, combat, veille, regards, escadrille, adversaires, arsenal, abordage, assaut, section, missiles). Toute modification de ces fichiers met à jour ce document.*

---

## 17. Modèle de dégâts fondé sur la physique (matériaux × cinétique × conduction)

**Règle** : une technologie ne fait jamais « +30 % de dégâts ». Elle modifie des **paramètres physiques** — température de la zone thermique de l'explosion (`zone_thermique_large`), vitesse du souffle (`souffle_rapide`), pénétration cinétique (`penetration_kinetique`), conduction de l'impulsion (`conduction_emp`), divergence du faisceau (`divergence_reduite`), pression du jet (`pression_plasma`) — et les dégâts se **calculent** depuis les propriétés des matériaux et la cinétique. Les moyennes sont des raccourcis de jeu, pas une modélisation atome par atome.

### 17.1 Propriétés réelles des matériaux (`chantier/contenu.py` MATERIAUX)
| Matériau | densité | résistance | conduction |
|---|---|---|---|
| acier | 7,85 | 500 | 0,6 |
| aluminium | 2,7 | 250 | 1,0 |
| régolithe fritté | 2,4 | 300 | 0,2 |
| titane | 4,5 | 700 | 0,5 |
| composite carbone | 1,6 | 600 | 1,3 |
| alliage magnétique | 7,9 | 450 | 0,6 |

Chaque paroi a aussi `blindage_kg` (plaques 10–200 mm), une plage de température et une **surtension supportée** (`chantier/pieces.txt`), et chaque objet a `inflammable`, `craint=eau/chaud/rayons`, `cat=electronique`, `usure` (`objets/donnees/physique.txt`). Les parois peuvent être **conductrices** ou **isolantes** (propositions : `paroi_conductrice`, `paroi_isolante`) — la conduction décide par où passe une EMP ou une surtension.

### 17.2 Calcul de la perforation d'une paroi
```
E = ½·m·|v_rel|² + énergie_propre(charge)          # cinétique + thermique de la charge
# la famille de l'arme choisit le canal de dépôt (FAMILLES: perce, bouclier, vise)
resistance_effective = materiau.resistance × epaisseur_mm/10 + blindage_kg × 2
                    + bonus blindage réactif/ablatif (une fois)
perforation = E / resistance_effective            # > 1 : la paroi cède
restant = max(0, E - resistance_effective)         # énergie qui traverse vers l'intérieur
si famille vise "electronique" et paroi.conduction > 0,5 : dégâts EMP se propagent aux salles voisines
si paroi incendiée (temperature > seuil et inflammable des objets) : feu dans la pièce
si objet cat=electronique et surtension > sa surtension supportée : objet détruit
```
Pseudo-code de l'impact sur la coque :
```
impact(coque, case, E, famille):
  paroi = fiche_face(sorte, materiau, blindage_kg)
  if E > paroi.resistance:  breach(case)          # trou, perte d'air, dépressurisation
      propager_air(case)                             # l'air fuit vers les salles reliées
  else:  etat[case] -= E / paroi.resistance × 1000    # état 0..1000, fissures
  objets = objets_de_la_case
  for o in objets: si o.inflammable et E thermique > seuil: feu(o)
  for o in objets: si o.cat=="electronique" et E_emp > o.surtension: detruire(o)
  reseaux = reseaux_qui_passent(case)               # courant, données, eau
  for r in reseaux: couper(r, case)                   # un câble coupé isole la salle
```

### 17.3 Dégâts au vaisseau : ce qui se propage
Un impact ne touche pas « la coque » en général : brèche → perte d'air → tenues EVA (8 h) → fermeture des portes (condamne peut-être ceux derrière) ; câble coupé → courant/données/eau interrompus → machines hors plage → rendement nul ; surtension (réacteur qui lâche) → dégâts dans toute la salle selon `surtension supportée` ; feu → chaleur locale → circuit d'eau → radiateurs. Tout cela existe déjà (`docs/pieces.md`, `chantier/courant.py`, `chantier/reseaux.py`, `chantier/climat.py`) et le combat y écrit directement.

---

## 18. Le corps réel : anatomie, lésions, psyché

Pas de « PV ». Le modèle existe dans `chantier/sante.py` (2271 lignes) et `chantier/psyche.py` :

### 18.1 Anatomie (`ANATOMIE`, 28 parties)
tête, thorax, abdomen, bras/jambes G/D, yeux G/D, cœur, poumons G/D, foie, reins G/D, estomac, intestin, cou, colonne, mâchoire, voies respiratoires, oreilles G/D, mains G/D, pieds G/D, pancréas, rate, gonades, organe reproducteur. Chaque partie a des **couches** (`PROFONDEURS` = épiderme, derme, hypoderme, muscle, os, organe), un volume de **sang**, et éventuellement `membre: True` (garrot possible, prothèse possible).

### 18.2 Mécanismes de blessure (`MECANISMES`)
| Mécanisme | ouvert | hémorragie externe | interne | contamination | nécrose | douleur |
|---|---|---|---|---|---|---|
| contondant | 0 | 0 | 0,20 | 0 | 0,08 | 0,90 |
| tranchant | 1 | 1,0 | 0,12 | 0,28 | 0,04 | 0,85 |
| perforant | 1 | 0,65 | 0,55 | 0,42 | 0,12 | 0,95 |
| écrasement | 1 | 0,45 | 0,60 | 0,45 | 0,58 | 1,00 |
| brûlure | 0 | 0 | 0 | 0,12 | 0,72 | 1,00 |
| chimique | 0 | 0 | 0 | 0 | 0,65 | 0,95 |
| froid | 0 | 0 | 0 | 0 | 0,70 | 0,55 |
| irradiation | 0 | 0 | 0,02 | 0 | 0,38 | 0,20 |

Correspondance arme → mécanisme : cinétique/perforant → `perforant` ; explosion/souffle → `contondant`/`écrasement` ; laser/plasma/thermique → `brulure` ; chimique → `chimique` ; cryo → `froid` ; rayonnement/EMP → `irradiation` ; abordage au corps à corps → `tranchant`/`contondant`.

### 18.3 Lésion, guérison, infections, cerveau
```
lesion = {partie, mecanisme, profondeur (couche atteinte), tissus: {couche: {vivant, necrose}},
          hemorragie_externe, hemorragie_interne, douleur, ...}
guérison par couche (/jour): epiderme 1/4, derme 1/7, hypoderme 1/10, muscle 1/21, os 1/42, organe: jamais
infections (AGENTS: bacterie/virus/champignon, croissance, traitement antibiotique/antiviral/antifongique)
cerveau: 13 regions, connexions, ischemies, necrose irreversibles, deconnexion axonale diffuse
fonctions: coeur (volémie × choc), poumons (commande × voies respiratoires) -> asphyxie si voies atteintes
```
Une blessure à la tête peut léser des **régions cérébrales** (nécrose irréversible, ischémies) avec perte de fonctions (connectivité × fonction). L'**asphyxie** vient des voies respiratoires ou du sang (cœur) ; les **saignements** tuent par perte de sang (thorax 80, abdomen 70, cœur 60…).

### 18.4 Psyché (`chantier/psyche.py`)
Trois choses distinctes : **moral** (confiance, humeur), **équilibre** (ce que l'on peut), **maladies** (panique, dépression, bipolarité, schizophrénie, traumatisme…). En combat : `psyche.choc(c, noms, force=4+3×min(4, nb_blessés), "combat")` — chance de **traumatisme** apparaissant 30–90 jours plus tard, probabilité × chocs précédents, × (1,5 − équilibre/100), × moral. `solidite` (traits de personnalité) et `moral` modulent. Conséquence en combat : stress → réflexes allongés, ordres retardés, refus possibles dans les cas limites.

### 18.5 Pseudo-code d'un impact sur une personne
```
blessure(personne, partie, mecanisme, gravite, profondeur):
  tissus = tissus_atteints(partie, profondeur)          # jusqu'à la couche atteinte
  lesion.tissus[couche] = {vivant: -gravite, necrose: gravite × MECANISMES[mecanisme].necrose}
  lesion.hemorragie_externe = sang[partie] × externe × gravite
  lesion.hemorragie_interne  = sang[partie] × interne × profondeur_relative
  si partie == "tete" et profondeur >= os: leser_region_aleatoire(cerveau, gravite)
  si voies_respiratoires atteintes: asphyxie(personne)
  psyche.choc(c, [personne], gravite/100, "combat")
```

---

## 19. Guidage et capteurs embarqués des munitions et drones

**Règles** :
- **Pas de mode par défaut.** Une munition ou un drone sans mode de guidage équipé vole en balistique (inerte) — il faut monter explicitement un composant de guidage.
- **Le capteur n'est pas le guidage.** Un capteur embarqué (`nez_passif_propre`, `nez_actif_propre`, `capteur_propre_dimensionnable`, `capteur_propre_multispectral`) est une charge utile de détection, dimensionnable (plus le nez est gros/lourd, plus `vue`/`precision`/`portee` sont hauts — à la Aurora 4X). Il ne guide rien.
- **« guidage » est un tag**, pas une branche : il vaut pour ce qui est à l'entrecroisement (équipements mixtes). Les technologies restent dans leurs branches : capteurs → `14_capteurs`, liaisons → `15_transmissions`, inertiel → `02_propulsion`, guerre électronique → `20_guerre_electronique`, munitions → `21_armement`.
- **Plusieurs technologies par équipement** : chaque composant de guidage exige plusieurs technologies (ex. `guidage_radio_humain` exige `ordre_humain`, `liaison_laser`, `codes_correcteurs`), d'autres viennent renforcer (aides `+...`).
- **Version d'origine avant format optimisé** : une variante exige la technologie de sa version d'origine (ex. `guidage_radio_humain_renforce` exige `guidage_radio_souverain`) avant d'être disponible en version miniaturisée/optimisée.

| Mode (tag `guidage=`) | Composants | Propriété | Non piratable ? |
|---|---|---|---|
| `radio` | `guidage_radio_humain` (+ `_renforce`, `_redondant`, versions drone) | contrôle strictement humain par radio/laser | **oui** |
| `logiciel` | `contre_mesures_logicelles` (+ `_ia`, versions drone) | contre-mesures logicielles embarquées | résiste, pas invulnérable |
| `inertiel` | `centrale_inertielle` (+ `_precise`, versions drone) | vole sans émettre, insensible au brouillage radio | oui (pas de canal) |
| `laser` | `guidage_laser_montee` (+ `_double`) | monte sur le faisceau du vaisseau | oui si liaison laser |
| `relais` | `relais_guide_drone` (+ `_chaine`) | vaisseau → drone → drone → missile | chaîne de confiance |
| `programme` | `etages_programmes` (+ `_long`) | plusieurs étages/allumages à heures dites | selon liaison |
| aucun (défaut) | — | balistique, inerte | — |

Chaînes possibles : vaisseau → missile ; vaisseau → drone relais → missile ; vaisseau → drone → drone → missile ; missile à capteurs propres actifs/passifs, ou guidé depuis le vaisseau. Combinaisons libres.

---

## 20. Interdépendance et fonctionnement indirect du vaisseau

Le jeu fonctionne **indirectement** : le joueur ne « clique pas des dégâts », il subit des cascades. Chaînes réelles (déjà dans le code, le combat les déclenche) :

```
énergie:  réacteur -> courant -> machines/pompes/brouilleurs/bouclier -> armes
          si réacteur touché: choix d'alimentation; batterie 40 kWh; centrale moteurs en secours (-15 %)
          si surtension (source qui lâche): dégâts selon "surtension supportée" de chaque machine
chaleur:  machines + personnes + feux -> salle -> circuit d'eau -> radiateurs -> vide
          si radiateurs insuffisants: armes et réacteur bridés, machines s'usent (20 pts/1000/h au-delà de 100)
air:      brèche -> dépressurisation -> tenues EVA (8 h) -> portes étanches -> survie
          feu -> fumées -> voies respiratoires -> asphyxie
réseaux:  câble/data coupé -> salle isolée (capteurs, postes, piratage local)
équipage: blessure/stress/moral -> efficacité = compétence × min(santé, fatigue, eau, oxygène, moral)
          -> postes tenus moins bien -> ordres retardés, tirs moins bons, réparations plus lentes
          -> relève de poste (40 s), ou pupitre en mode "valider"
munitions/ergols: soute et réservoirs physiques; lanceur détruit = munitions perdues; dv = f(ergol restant)
```

Pseudo-code de propagation par pas (déjà effectif dans `chantier/`) :
```
par pas:
  pour chaque salle: bilan_chaleur(salle) -> circuit -> radiateurs; si surchauffe: usure machines, maladies
  pour chaque réseau (courant, air, eau, données): si tronçon coupé: isoler la branche
  pour chaque personne: besoins, fatigue, stress, lésions (saignement -> volémie -> coeur), guerison
  pour chaque poste: operateur = max(efficacite); si absent: passerelle à 650, sinon rien ne tire
```

---

## 21. Résumé des ajouts concrets sur cette branche

Entrées de catalogue ajoutées (format natif, testées par la suite du dépôt) :
- `objets/donnees/08_armes.txt` : 24 armes offensives (missiles perceur/antibouclier/viral/chimique/biologique/EMP/lourd… , canons flechettes/électrostatique/thermique/sonique/plasma dense/antiblindage, lasers bleu/vert/IR/balayage, maser de combat, canon à ondes de gravité), 16 composants de drones (moteurs ionique/plasma, nez optiques/radar, charges, réservoirs, batteries, canons, mitrailleuse, lance-torpille, veto, relais quantique), 10 pièces de munitions + 9 modes de guidage/capteurs embarqués.
- `objets/donnees/05_combat.txt` : 25 défenses (contre-missiles lourd/essaim, drone intercepteur, filet, leurres chaud/actif/sillage/neutrino/armé, boucliers électrostatique/ondes/frontal, blindages céramique/composite/ablatif/double coque, parois conductrice/isolante, brouilleurs omni/sillage/antinuke/IA/drones, parasurtenseur, filtre EMP, réseau mailles, garde IA, coupe-circuit), 16 salles/matériels, 14 personnels spécialisés, 8 outils personnels.
- `objets/donnees/07_detection.txt` : 16 détecteurs (lidar multispectral, radar SAR, interféromètre, ondes de gravité, UV, X, écoute profonde, gonio HF, champ magnétique, spectromètre de sillage, hyperspectral, radar passif avancé, qubits, sonar spatial, maser silencieux, IR haute résolution) et 8 furtivités.
- `technologies/donnees/20/21/22` : 38 technologies, toutes comme **paramètres physiques** (zone thermique, vitesse du souffle, pénétration, conduction, divergence, pression, guidage, miniaturisation…) — jamais de pourcentage de dégâts.

Voir aussi la section 13 pour les game changers et la section 17 pour le modèle de dégâts.

---

## 22. Logique de recherche et placement dans l'arbre

### 22.1 La logique : fondamentale → appliquée → militarisée → améliorée
Toute filière suit la logique de la recherche réelle, itérée sur tous les systèmes :
```
fondamentale (physique connue)  ex: radar, laser, fusion
  -> appliquée (démonstrateur civil)  ex: radar_balayage, laser_combat, optique_puissance
  -> militarisée (monté pour la guerre, mêmes pièces)  ex: radar_militarise, laser_militarise,
     missiles_militarises, bouclier_militarise, drone_militarise, brouillage_radar
  -> améliorée (caractéristiques augmentées, conso réduite)  ex: radar_econome, laser_econome,
     bouclier_econome, drone_econome, economie_energie, maintenance_preventive
```
Un brouilleur radar **est un radar** : mêmes technologies de base (`radar`, `radar_balayage`, `antenne_reseau`), mêmes dimensions (`taille=`, `type=balayage/dirige/large_bande`), autre emploi. **Les défenses ne sont pas une catégorie, ce sont des propriétés** : une pièce peut être à la fois émetteur radar et brouilleur (`brouilleur_omni`, `brouilleur_actif`, `brouilleur_drones` dérivent de `brouillage_radar`). Même logique pour bouclier (défense active), leurres (capteurs), blindage (matériaux).

### 22.2 Règles transverses
- **Règle de construction : un objet exige deux technologies ou plus** (AND), certaines communes entre pièces voisines ; **ou bien une seule technologie mère** — la recherche qui produit le premier modèle — mais cette tech mère doit elle-même dépendre de plusieurs technologies (vérifié : 168/168 objets conformes). D'autres technologies viennent en aides (`+...`) et améliorent la version.
- **Tout système a des dimensions et des types** : `taille=`, `type=`, `masse`, `kw` sur tous les capteurs, brouilleurs, armes, boucliers.
- **L'utilisation demande des pièces à part, ou une automatisation** : un capteur a besoin de sa console (`console_precision`), de courant (`kw`), et d'opérateurs formés (`formation_operateurs`, `formation_equipage`).
- **Des techs réduisent la dépendance en électricité** (`economie_energie`, `*_econome`) ; d'autres augmentent la précision **de la console qui contrôle** (`console_precision`) ou **de l'entraînement des hommes** (`formation_operateurs`) — pas seulement du capteur.
- Les techs ne rendent pas tout mauvais : elles ont des effets monde négatifs raisonnables (`conflits+2`, `ecologie-1`…).

### 22.3 Placement proposé des nouvelles technologies dans l'arbre
| Technologie | Palier proposé | Parents proposés (dans l'arbre) | Branche |
|---|---|---|---|
| `brouillage_radar` | 2 | radar_balayage, antenne_reseau, analyse_signaux | guerre_electronique |
| `radar_econome` | 2 | radar, semi_conducteurs_radiodurcis, electrotechnique | capteurs |
| `radar_militarise` | 3 | radar_balayage, antenne_reseau, traitement_signal | capteurs |
| `traitement_signal_avance` | 2 | traitement_signal, apprentissage_statistique, calculateurs_embarques | capteurs |
| `console_precision` | 1 | calculateurs_embarques, interface_naturelle, fusion_donnees | capteurs |
| `formation_operateurs` | 1 | compagnonnage, mediation, simulateur_bord | capteurs |
| `guidage_radio_souverain` | 2 | ordre_humain, liaison_laser, codes_correcteurs | transmissions |
| `guidage_par_drone` | 3 | drone_relais, antenne_reseau, relais_prives | transmissions |
| `centrale_inertielle` | 3 | ia_navigation, atomes_froids, volants_inertie | propulsion |
| `contre_mesures_embarquees` | 3 | logiciel_prouve, mise_a_jour_sure, durcissement | guerre_electronique |
| `capteurs_miniatures` | 3 | capteurs_quantiques, detecteurs_quantiques, films_minces | capteurs |
| `etages_programmes` | 3 | guidage_autonome, calculateurs_embarques | armement |
| `autonomie_etendue` | 4 | guidage_autonome, ia_tactique, batteries_solides | armement |
| `laser_militarise` | 2 | laser_combat, optique_puissance, electrotechnique | armement |
| `laser_econome` | 2 | laser_combat, thermophotovoltaique, semi_conducteurs_radiodurcis | armement |
| `missiles_militarises` | 2 | missiles_chimiques, guidage_autonome, discipline_navale | armement |
| `logistique_militaire` | 1 | discipline_navale, controle_avaries, munitions_atelier | armement |
| `economie_energie` | 1 | electrotechnique, semi_conducteurs_radiodurcis, calculateurs_embarques | armement |
| `maintenance_preventive` | 1 | controle_avaries, jumeau_structure, apprentissage_statistique | armement |
| `formation_equipage` | 1 | compagnonnage, mediation, simulateur_bord | armement |
| `zone_thermique_large`, `souffle_rapide`, `penetration_kinetique`, … (14 paramètres physiques) | 1–3 | leurs bases (charge_fission, tungstene, laser_combat…) | armement |
| `bouclier_militarise` | 3 | bouclier, controle_plasma, aimants_haute_temperature | defense |
| `bouclier_econome` | 2 | bouclier, supraconducteur_ambiant, supercondensateurs | defense |
| `drone_militarise` | 2 | drone_escorte, decision_machine, salve_coordonnee | defense |
| `drone_econome` | 2 | drone_haute_acceleration, batteries_solides, photovoltaique | defense |
| `blindage_epais`, `repartition_blindage`, `conduction_isolante`, `surtension_absorbee`, `feu_controle`, `recuperation_chaleur`, `antimissile_rapide`, `essaim_defense_dense`, `survie_modulaire` | 1–3 | leurs bases (metallurgie, durcissement, controle_avaries…) | defense |
| `brouillage_puissant`, `leurres_haute_fidelite`, `usurpation_fine`, `attaque_par_sillage`, `contre_ia`, `honeytoken_avance`, `steganographie`, `zero_trust` | 2–3 | leurs bases (brouillage_cible, leurres_calibres, piege_numerique…) | guerre_electronique |

Le placement réel est tiré par la graine de la partie (prérequis tranchés, impasses, détours) : cette table est la **position proposée** (palier + parents), pas un ordre imposé.

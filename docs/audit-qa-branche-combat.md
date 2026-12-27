# Audit QA — branche `vibe/systeme-combat-1cce6e` (PR #1) et état du jeu Le Vaisseau

Date : 27 décembre 2026. Auditeur : QA (rôle demandé). Dépôts audités : `Game-generation/Le-vaisseau` et `Game-generation/noyau-universel` (PR #1 dans chacun, brouillon, branche identique `vibe/systeme-combat-1cce6e`).

## 1. État des dépôts et des PR

| Élément | État |
|---|---|
| `main` (Le-vaisseau) | branche par défaut, dernière activité : fusions de `claude/project-thread-*` (vol, spirale, régimes moteurs) |
| PR #1 Le-vaisseau | **DRAFT**, 12 fichiers, +1057/−38, branche `vibe/systeme-combat-1cce6e` |
| PR #1 noyau-universel | **DRAFT**, `docs/C11_SYSTEME_DE_COMBAT.md`, branche identique |
| Tests | `test_objets` + `test_filiere` : 84 essais OK sur la branche ; suite complète très longue (simulations monde) |
| Jouabilité (smoke) | `python3 -m vaisseau --jouer --graine parole --sans-navigateur` sert HTTP 200, page « À bord » sur 127.0.0.1 ; `python3 -m technologies 7 depart/siecle` et `python3 -m societe 7 5 populations` répondent. L'exemple `vaisseau/exemples/la-parole.json` est refusé (sauvegarde d'une autre version — conforme à l'avertissement documenté). |

## 2. Le jeu en deux parties

### 2.1 L'univers et son évolution (le monde, hors partie)
- **Chronologie 2156–2256** : un siècle simulé (`python3 -m technologies 7 siecle`), découvertes, impasses, technologies fermées par graine.
- **Arbre technologique** : 34 branches, 7 filières, ~1 400 technologies (1 085 lignes spécifiques sur `main`, 1 141 sur la branche auditée), tirages par graine, prérequis, révélations par faits de jeu.
- **Monde vivant** : `societe/` — lieux (Terre, Lune, Vénus, Mars, Ceinture), populations (colère, santé, inégalités…), organisations, flux, doctrines, enjeux, information fiable ou non selon relations et distances.
- **Physique** : 3D + gravitation (SPATIAL3D), newtonien < 0,01 c puis boosts de Lorentz, pas de FTL, pas de gravité artificielle, chaleur/énergie/masse comme seules limites.

### 2.2 Le gameplay d'une partie normale (la carrière)
- **Mode Vaisseau** : gestion à l'heure, type *Dwarf Fortress* — modules (passerelle, réacteur, survie, propulsion, radiateurs, capteurs, IA, infirmerie, atelier, quartiers, soute), équipage avec besoins, compétences, liens, attentes, grades ; le joueur donne ordres et priorités.
- **Mode Combat** : à la minute/par pas, lit l'état réel du vaisseau et y écrit les conséquences (dégâts par module, blessures anatomiques réelles — `chantier/sante.py` : 28 parties, 6 couches de tissus, 8 mécanismes, cerveau, psyché — pas de « PV »), salves de missiles, capteurs, leurres, drones, piratage, abordage simulé compartiment par compartiment.
- **Deux jeux en un** (décision C-D1) + vue 3D desktop (Qt, branche expérimentale) + playtest intégré documenté (`PLAYTEST.md`, `docs/playtest/` : validation 814 essais OK sur la branche playtest, registre des non-intégrés).
- **Double jeu** (trahir) permis, jamais obligatoire.

## 3. Critique (QA)

Points forts : cohérence univers/gameplay (le combat lit le vaisseau réel), modèles organiques très poussés (santé, psyché), tests nombreux, playtest documenté, sakodo propre (bibliothèque standard, CPU, hors ligne).

Points de vigilance :
- La suite complète est très lente (centaines de secondes) — CI à surveiller.
- `docs/a-faire/README.md` prévient que la branche 3D seule fait disparaître la carrière au lancement — ne pas fusionner telle quelle.
- Les sauvegardes anciennes cessent de marcher (documenté, OK).
- Quelques tests statistiques couplés à la taille de l'arbre (ex. tirage `reseau_tir`, vivres serrés) : ajouter des technologies exige de revalider ces tirages — la branche auditée les a revalidés.

## 4. Audit du travail préparatoire (branche mistral, PR #1)

### 4.1 Contenu
- `docs/systeme-de-combat.md` (764 lignes, 22 sections) : document maître de conception du système de combat — aucun code.
- `objets/donnees/05_combat.txt`, `07_detection.txt`, `08_armes.txt` (+168 objets : armes, défenses, leurres, capteurs, furtivités, composants drones, munitions, salles, personnels, outils, guidage) ; `technologies/donnees/02,14,15,20,21,22` (+56 technologies).
- `noyau-universel` : `docs/C11_SYSTEME_DE_COMBAT.md` (forme générique + formules-contrats + propositions de briques).

### 4.2 Conformité (règles du dépôt vérifiées)
- Chaque nouvelle technologie débouche sur ≥2 objets ; chaque nouvel objet exige ≥2 technologies requises (ou une tech mère à plusieurs parents) — 168/168 conformes.
- Technologies comme **paramètres physiques** (jamais % de dégâts) ; dégâts = matériaux × cinétique × blindage.
- Guidage = tag (pas de branche dédiée), pas de mode par défaut, capteur ≠ guidage, version d'origine avant variante optimisée.
- `test_objets` + `test_filiere` OK sur la branche.

### 4.3 Place dans le jeu
Le travail est **préparatoire et cohérent avec le jeu existant** : il réutilise la nomenclature et les catalogues existants, respecte les décisions C-D8 à C-D12, et documente ce que le code fait déjà (combat-spatial.md, espace.py, sante.py) plus des extensions proposées. **Il a sa place en tant que documentation de conception**, à fusionner après relecture humaine (les responsables tranchent, cf. AGENTS.md) ; les entrées de catalogue ajoutées sont directement utilisables mais devraient passer par la revue de l'équipe (deux équipes, un seul jeu).

### 4.4 Recommandations
1. Faire relire `docs/systeme-de-combat.md` par l'équipe responsable avant toute fusion (règle des deux équipes).
2. Ne pas fusionner la branche 3D seule (cf. a-faire).
3. Surveiller le temps de la suite complète en CI.
4. Le noyau-universel (C11) reste une proposition : à discuter dans `docs/PLAN_AVANCEMENT.md` avant d2019y prendre place.

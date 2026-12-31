# Robot navigateur v2 — Neon Grid

## 1. Présentation du projet

**Robot navigateur** est un projet développé en Python dont l'objectif est de simuler la navigation d'un robot dans une grille de dimensions 60 × 60. Le robot doit trouver un chemin entre une position de départ et une position d'arrivée tout en évitant les obstacles présents dans son environnement.

Le projet permet d'étudier et de comparer plusieurs algorithmes de recherche de chemin, notamment BFS et A*, ainsi que leurs versions limitées dans le temps.

Cette **version 2** reprend intégralement la logique, les algorithmes, les fichiers et les fonctionnalités de la version d'origine. Seuls l'habillage graphique, les animations, les couleurs et le confort d'utilisation ont été retravaillés dans un style **arcade néon / cyber**.

![Écran d'accueil](docs/captures/01-accueil.png)

## 2. Objectifs

Les principaux objectifs du projet sont :

- Implémenter des algorithmes de recherche de chemin.
- Permettre au robot de se déplacer dans une grille contenant des obstacles.
- Comparer les performances des algorithmes BFS et A*.
- Étudier l'influence des obstacles sur la navigation.
- Mesurer le temps d'exécution et la mémoire utilisée par les algorithmes.
- Proposer une interface graphique simple pour visualiser la navigation du robot.

## 3. Fonctionnalités principales

Le programme propose les fonctionnalités suivantes :

- Création d'une grille de navigation de 60 × 60 cases.
- Définition d'une position initiale et d'une position finale.
- Gestion des obstacles dans l'environnement.
- Recherche d'un chemin avec l'algorithme BFS.
- Recherche d'un chemin avec l'algorithme A*.
- Exécution de versions limitées dans le temps des algorithmes.
- Visualisation du déplacement du robot à travers une interface graphique.
- Évaluation et comparaison des performances des algorithmes.

### Nouveautés de la v2 (design et animations uniquement)

- **Thème « Neon Grid »** : fond sombre, grille lumineuse, obstacles néon, chemin turquoise en halo, balise d'arrivée dorée pulsante.
- **Robot animé** : déplacement fluide entre les cases (interpolation), regard orienté vers la direction du mouvement, flamme de propulseur, antenne clignotante et halo.
- **Chemin animé** : tracé lumineux avec impulsions qui circulent le long du chemin ; en niveau 3, BFS (ambre) et A* (violet) sont affichés côte à côte en pointillés animés.
- **Particules** : étincelles à l'apparition / disparition des obstacles, pluie de confettis à l'arrivée.
- **HUD arcade** : logo néon, badge de niveau, boutons animés au survol, cartes de statistiques, barre de progression, journal de statut coloré, légende des couleurs.
- **Écran d'accueil** au lancement et **overlay « Mission accomplie »** à l'arrivée (avec nombre de pas et durée du trajet).
- **Sons arcade** (bibliothèque standard `winsound` sous Windows) avec bouton `♪ Sons : ON / OFF`.

> La grille, les positions de départ / arrivée, les probabilités, les délais, la limite de temps, les algorithmes BFS / A*, les trois niveaux et les 17 tests unitaires sont **inchangés**. Seuls `ui.py`, `config.py` et ce `README.md` ont été retravaillés.

## 4. Algorithmes utilisés

### 4.1. BFS (Breadth-First Search)

BFS est un algorithme de recherche en largeur. Il explore les cases voisines progressivement, niveau par niveau, jusqu'à atteindre la destination.

Dans une grille où les déplacements ont tous le même coût, BFS permet de trouver un chemin optimal, c'est-à-dire un chemin contenant le nombre minimal de déplacements.

### 4.2. A* (A-Star)

A* est un algorithme de recherche informée qui utilise une fonction d'évaluation composée de deux éléments :

- Le coût réel du chemin parcouru.
- Une estimation de la distance restante jusqu'à la destination.

Dans ce projet, l'heuristique utilisée est la distance de Manhattan.

A* permet généralement d'explorer moins de cases que BFS grâce à son orientation vers la destination.

### 4.3. Versions limitées dans le temps

Le projet comprend également des versions de BFS et A* qui disposent d'une limite de temps d'exécution.

Cette fonctionnalité permet d'observer le comportement des algorithmes lorsque le temps disponible pour la recherche est limité.

### 4.4. Les trois niveaux dans l'interface

| Bouton | Niveau | Comportement |
|---|---|---|
| `LANCER` | Niveau 1 | Recherche BFS d'un chemin dans une grille à obstacles fixes et affichage du trajet. |
| `NIVEAU 2 : OBSTACLES MOBILES` puis `LANCER` | Niveau 2 | Les obstacles se déplacent en temps réel ; le robot recalcule son itinéraire à chaque pas. |
| `NIVEAU 3 : COMPARER BFS / A*` puis `LANCER` | Niveau 3 | Comparaison dynamique BFS / A* (temps, cases explorées, longueur), puis le robot rejoint l'arrivée avec A*. |

Un clic sur une case de la grille ajoute ou retire un obstacle.

## 5. Environnement technique

| Technologie | Utilisation |
|---|---|
| Python | Langage de programmation |
| Tkinter | Création de l'interface graphique (aucune dépendance externe) |
| `winsound` | Effets sonores arcade (bibliothèque standard, Windows) |
| `unittest` | Tests unitaires des algorithmes |
| PyInstaller | Génération du fichier exécutable de la v1 |
| Git | Gestion des versions |
| GitHub | Hébergement du projet |

## 6. Structure du projet

```text
gestion-robot_v2/
│
├── main.py
├── grid.py
├── search.py
├── ui.py
├── config.py
├── metrics.py
│
├── tests/
│   └── test_search.py
│
├── docs/
│   ├── captures/
│   ├── notes.md
│   └── sujet.pdf
│
├── README.md
└── .gitignore
```

### Description des fichiers

- `main.py` : point d'entrée principal du programme.
- `grid.py` : gestion de la grille de navigation.
- `search.py` : implémentation des algorithmes de recherche.
- `ui.py` : interface graphique « Neon Grid » (HUD, animations, particules, sons).
- `config.py` : configuration générale du projet (grille, palette de couleurs, polices, durées d'animation).
- `metrics.py` : mesure des performances et de la mémoire utilisée.
- `tests/test_search.py` : tests unitaires des algorithmes.
- `docs/captures/` : captures d'écran de la v2.
- `docs/sujet.pdf` : énoncé du mini-projet.
- `.gitignore` : définit les fichiers et dossiers ignorés par Git.

## 7. Installation et exécution

### Prérequis

Avant de lancer le projet, il faut disposer de Python installé sur son ordinateur (Tkinter est inclus avec Python). Aucune bibliothèque supplémentaire n'est nécessaire.

### Lancer le programme

1. Cloner le dépôt GitHub :

```bash
git clone https://github.com/ahmed-yahiaoui2004/gestion-robot_v2.git
```

2. Accéder au dossier du projet :

```bash
cd gestion-robot_v2
```

3. Exécuter le programme :

```bash
python main.py
```

## 8. Exécution des tests

Pour vérifier le fonctionnement des algorithmes, exécuter la commande suivante depuis le dossier principal :

```bash
python -m unittest discover -s tests
```

Le projet contient 17 tests unitaires permettant de vérifier différents comportements des algorithmes de recherche.

## 9. Captures d'écran de la v2

| Niveau 1 — chemin trouvé | Niveau 1 — avec obstacles |
|---|---|
| ![Niveau 1](docs/captures/02-niveau1.png) | ![Niveau 1 avec obstacles](docs/captures/03-niveau1-obstacles.png) |

| Niveau 3 — comparaison BFS / A* | Niveau 3 — robot en route avec A* |
|---|---|
| ![Comparaison BFS A*](docs/captures/04-niveau3-comparaison.png) | ![Robot en route](docs/captures/05-niveau3-robot.png) |

| Niveau 2 — obstacles mobiles | Victoire |
|---|---|
| ![Niveau 2](docs/captures/07-niveau2-robot.png) | ![Mission accomplie](docs/captures/06-victoire.png) |

## 10. Version exécutable

La version exécutable `dist/Robot navigateur.exe` générée avec PyInstaller correspond à la **v1** et reste disponible dans le dépôt d'origine :

https://github.com/ghanouyns/robot-nav

La v2 se lance directement avec `python main.py`.

## 11. Conclusion

Ce projet nous a permis de mettre en pratique les notions de recherche de chemin et d'algorithmique à travers la navigation d'un robot dans une grille.

L'implémentation de BFS et A* permet de comprendre les différences entre la recherche non informée et la recherche informée. La comparaison de leurs performances permet également de mieux comprendre leur comportement dans un environnement contenant des obstacles.

Enfin, la réalisation de l'interface graphique facilite la visualisation des résultats et rend le fonctionnement du système plus compréhensible. La v2 apporte une expérience visuelle de type jeu vidéo (animations, particules, HUD, sons) sans modifier la logique algorithmique d'origine.

## 12. Dépôts GitHub

- Projet d'origine (v1) : https://github.com/ghanouyns/robot-nav
- Projet v2 : https://github.com/ahmed-yahiaoui2004/gestion-robot_v2

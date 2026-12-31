# =====================================================================
#  Robot Navigateur v2 — configuration générale
#  (grille, couleurs, polices, animations)
# =====================================================================

NB_LIGNES = 60
NB_COLONNES = 60

TAILLE_CASE = 12
MARGE = 16

# ---------------------------------------------------------------------
#  Palette « Neon Grid » (thème arcade sombre)
# ---------------------------------------------------------------------
COULEUR_FOND = "#060A17"            # fond de la grille
COULEUR_LIGNES = "#12213C"          # lignes fines de la grille
COULEUR_LIGNES_FORTE = "#1D3559"    # lignes tous les 10 pas
COULEUR_BORD_GRILLE = "#1E4A7A"     # cadre extérieur de la grille
COULEUR_CASE_ALTERNEE = "#080E20"   # bandes horizontales très discrètes

COULEUR_OBSTACLE = "#4D7CFF"        # contour néon des obstacles
COULEUR_OBSTACLE_FOND = "#14244A"   # remplissage des obstacles
COULEUR_OBSTACLE_HAUT = "#2F55A3"   # reflet haut des obstacles

COULEUR_ARRIVEE = "#FFD166"         # balise d'arrivée (or)
COULEUR_DEPART = "#38F5A5"          # plot de départ (vert néon)
COULEUR_CHEMIN = "#00F5D4"          # chemin final (turquoise néon)
COULEUR_ROBOT = "#00E5FF"           # robot (cyan)

EPAISSEUR_CHEMIN = 3

DEPART_DEFAUT = (0, 0)
ARRIVEE_DEFAUT = (59, 59)

TITRE_FENETRE = "Robot Navigateur v2 — Neon Grid"

# ---------------------------------------------------------------------
#  Panneau HUD
# ---------------------------------------------------------------------
LARGEUR_PANNEAU = 320

COULEUR_PANNEAU = "#0A1024"
COULEUR_CARTE = "#0E1832"
COULEUR_CARTE_BORD = "#1D3766"
COULEUR_TEXTE = "#E8F4FF"
COULEUR_TEXTE_DIM = "#7F95BD"

COULEUR_ACCENT = "#00E5FF"          # cyan
COULEUR_ACCENT2 = "#FF3CAC"         # magenta
COULEUR_SUCCES = "#38F5A5"          # vert néon
COULEUR_AVERTISSEMENT = "#FFC857"   # ambre
COULEUR_DANGER = "#FF5C7A"          # rouge corail

COULEUR_BFS = "#FFB020"             # chemin BFS (ambre)
COULEUR_ASTAR = "#B388FF"           # chemin A* (violet)

POLICE_TITRE = "Bahnschrift"
POLICE_MONO = "Consolas"
POLICE_SYMBOLE = "Segoe UI Symbol"

# ---------------------------------------------------------------------
#  Progression (logique inchangée)
# ---------------------------------------------------------------------
PROBA_OBSTACLE_ALEATOIRE = 0.15

DELAI_ANIMATION_MS = 100
INTERVALLE_OBSTACLES_MS = 100
PROBA_DEPLACEMENT = 0.3
LIMITE_TEMPS = 0.06

# ---------------------------------------------------------------------
#  Animations (v2)
# ---------------------------------------------------------------------
ANIMATION_MS = 25                   # période d'une frame (40 FPS)
ROBOT_TWEEN_MS = 92                 # glissement du robot entre deux cases
VITESSE_PULSES = 0.55               # vitesse des impulsions le long du chemin
DUREE_ACCUEIL_BATTEMENT = 4.0       # clignotement du message d'accueil
VICTOIRE_DUREE_S = 2.8              # durée de l'overlay « Mission accomplie »
MAX_PARTICULES = 420                # plafond de particules simultanées
SONS_ACTIFS = True                  # sons arcade (winsound, Windows)

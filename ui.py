# =====================================================================
#  Robot Navigateur v2 — interface « Neon Grid »
#  Même logique, mêmes algorithmes, mêmes niveaux que la v1 :
#  seule l'habillage (design, couleurs, animations, HUD, sons) change.
# =====================================================================

import bisect
import ctypes
import math
import random
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

# Rendu net sur les écrans Windows mis à l'échelle (125 %, 150 %...)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

try:
    import winsound
    _SONS_DISPONIBLES = True
except ImportError:          # hors Windows : l'application reste 100 % fonctionnelle
    _SONS_DISPONIBLES = False

import config

from grid import Grille

from search import bfs_limite_temps, astar_limite_temps
from metrics import mesurer_recherche_limitee


# ---------------------------------------------------------------------
#  Petits utilitaires couleur / géométrie
# ---------------------------------------------------------------------

def _hex_vers_rgb(couleur):
    couleur = couleur.lstrip("#")
    return tuple(int(couleur[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_vers_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in rgb)


def melanger(couleur_a, couleur_b, t):
    """Interpole linéairement entre deux couleurs hexadécimales (t ∈ [0, 1])."""
    a = _hex_vers_rgb(couleur_a)
    b = _hex_vers_rgb(couleur_b)
    return _rgb_vers_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


def eclaircir(couleur, facteur):
    return melanger(couleur, "#FFFFFF", facteur)


def assombrir(couleur, facteur):
    return melanger(couleur, "#000000", facteur)


def _rect_arrondi(canvas, x1, y1, x2, y2, rayon, **options):
    """Dessine un rectangle aux coins arrondis (polygone lissé) sur un Canvas."""
    r = max(0.0, min(rayon, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    points = [
        x1 + r, y1, x2 - r, y1, x2 - r, y1,
        x2, y1, x2, y1 + r, x2, y1 + r,
        x2, y2 - r, x2, y2 - r, x2, y2,
        x2 - r, y2, x2 - r, y2, x1 + r, y2,
        x1 + r, y2, x1, y2, x1, y2 - r,
        x1, y2 - r, x1, y1 + r, x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **options)


def _ease_out_back(x):
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (x - 1.0) ** 3 + c1 * (x - 1.0) ** 2


# ---------------------------------------------------------------------
#  Bouton néon animé (Canvas) — mêmes commandes que les boutons d'origine
# ---------------------------------------------------------------------

class BoutonNeon(tk.Canvas):

    def __init__(self, parent, texte, commande, couleur, hauteur=38,
                 primaire=False, icone=None):
        super().__init__(parent, height=hauteur, bg=config.COULEUR_PANNEAU,
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self._texte = texte
        self._commande = commande
        self._couleur = couleur
        self._primaire = primaire
        self._icone = icone
        self._hauteur = hauteur
        self._survol = False
        self._presse = False
        self._actif = False
        self._focus = False

        self.bind("<Configure>", lambda e: self._dessiner())
        self.bind("<Enter>", self._entrer)
        self.bind("<Leave>", self._sortir)
        self.bind("<Button-1>", self._appuyer)
        self.bind("<ButtonRelease-1>", self._relacher)
        self.bind("<FocusIn>", self._prendre_focus)
        self.bind("<FocusOut>", self._perdre_focus)
        self.bind("<Return>", lambda e: self.invoquer())
        self.bind("<space>", lambda e: self.invoquer())
        self.after_idle(self._dessiner)

    # --- état ---------------------------------------------------------
    def set_actif(self, actif):
        if self._actif != actif:
            self._actif = actif
            self._dessiner()

    def invoquer(self):
        if callable(self._commande):
            self._commande()

    def _entrer(self, event):
        self._survol = True
        self._dessiner()

    def _sortir(self, event):
        self._survol = False
        self._presse = False
        self._dessiner()

    def _appuyer(self, event):
        self._presse = True
        self.focus_set()
        self._dessiner()

    def _relacher(self, event):
        etait_presse = self._presse
        self._presse = False
        self._dessiner()
        if etait_presse and 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height():
            self.invoquer()

    def _prendre_focus(self, event):
        self._focus = True
        self._dessiner()

    def _perdre_focus(self, event):
        self._focus = False
        self._dessiner()

    # --- rendu --------------------------------------------------------
    def _dessiner(self):
        self.delete("all")
        w = self.winfo_width()
        h = self._hauteur
        if w <= 1:
            w = config.LARGEUR_PANNEAU - 28
        r = 9

        if self._primaire:
            fond = self._couleur
            if self._survol:
                fond = eclaircir(fond, 0.18)
            if self._presse:
                fond = assombrir(fond, 0.18)
            couleur_texte = "#031420"
            bord = eclaircir(fond, 0.35)
        else:
            if self._actif:
                fond = melanger(self._couleur, config.COULEUR_PANNEAU, 0.42)
            elif self._presse:
                fond = melanger(self._couleur, config.COULEUR_PANNEAU, 0.52)
            elif self._survol:
                fond = melanger(self._couleur, config.COULEUR_PANNEAU, 0.74)
            else:
                fond = melanger(self._couleur, config.COULEUR_PANNEAU, 0.87)
            couleur_texte = "#FFFFFF" if (self._survol or self._actif) else eclaircir(self._couleur, 0.55)
            if self._survol or self._actif or self._presse:
                bord = self._couleur
            else:
                bord = melanger(self._couleur, config.COULEUR_PANNEAU, 0.42)

        if self._focus:
            bord = "#FFFFFF"

        # halo extérieur
        halo = melanger(self._couleur, config.COULEUR_PANNEAU, 0.6)
        if self._survol or self._actif:
            halo = melanger(self._couleur, config.COULEUR_PANNEAU, 0.3)
        _rect_arrondi(self, 1, 1, w - 1, h - 1, r, fill="", outline=halo, width=1)

        if self._survol or self._actif:
            _rect_arrondi(self, 1.8, 1.8, w - 1.8, h - 1.8, r - 0.5,
                          fill="", outline=melanger(self._couleur, config.COULEUR_PANNEAU, 0.18), width=2)

        # corps
        _rect_arrondi(self, 2.6, 2.6, w - 2.6, h - 2.6, r - 1.2, fill=fond, outline=bord,
                      width=1.5 if (self._survol or self._actif) else 1)

        # reflet supérieur (effet verre)
        if self._primaire:
            self.create_line(14, 5, w - 14, 5, fill=eclaircir(fond, 0.45), width=1)
        elif self._survol or self._actif:
            self.create_line(14, 5, w - 14, 5, fill=melanger(self._couleur, fond, 0.55), width=1)

        # icône + libellé
        if self._icone:
            self.create_text(23, h / 2, text=self._icone,
                             font=(config.POLICE_SYMBOLE, 11, "bold"), fill=couleur_texte)
            self.create_text(w / 2 + 9, h / 2, text=self._texte,
                             font=(config.POLICE_TITRE, 10, "bold"), fill=couleur_texte)
        else:
            self.create_text(w / 2, h / 2, text=self._texte,
                             font=(config.POLICE_TITRE, 10, "bold"), fill=couleur_texte)


# ---------------------------------------------------------------------
#  Application
# ---------------------------------------------------------------------

class Application:

    def __init__(self):

        # --- état logique (identique à la v1) -------------------------
        self.grille = Grille()

        self.chemin = None
        self.chemin_bfs = None
        self.chemin_astar = None

        self.nb_explores = 0
        self.longueur_chemin = 0

        self.robot = None
        self.tick = 0

        self.robot_demarre = False
        self.niveau2_actif = False

        self.niveau3_prepare = False
        self.niveau3_actif = False
        self.niveau3_comparaison_active = False

        self.id_after = None
        self.temps = 0

        # --- état d'affichage / animation (v2) ------------------------
        self.sons_actifs = config.SONS_ACTIFS
        self._son_verrou = threading.Lock()

        self._robot_case = None
        self._robot_px = None
        self._robot_anim = None
        self._regard = (0.0, 0.0)

        self._obstacles_vus = None
        self._items_obstacles = {}
        self._particules = []

        self._victoire_t = None
        self._etait_arrive = False
        self._accueil = True
        self._progression = 0.0

        # chrono / compteur de trajet (affichage uniquement)
        self._pas_parcourus = 0
        self._t_debut_trajet = None
        self._duree_trajet = 0.0

        self._id_anim = None
        self._derniere_frame = time.perf_counter()

        # --- fenêtre ---------------------------------------------------
        self.fenetre = tk.Tk()
        # garde les proportions prévues (1 pt = 1,333 px) même sur écran HiDPI
        self.fenetre.tk.call("tk", "scaling", 96.0 / 72.0)
        self.fenetre.title(config.TITRE_FENETRE)
        self.fenetre.configure(bg=config.COULEUR_FOND)
        self.fenetre.resizable(False, False)

        self._largeur = (
            config.NB_COLONNES * config.TAILLE_CASE
            + 2 * config.MARGE
        )
        self._hauteur = (
            config.NB_LIGNES * config.TAILLE_CASE
            + 2 * config.MARGE
        )

        self.fond_canvas = tk.Frame(self.fenetre, bg=config.COULEUR_BORD_GRILLE, padx=2, pady=2)
        self.fond_canvas.pack(side=tk.LEFT, padx=(12, 6), pady=10)

        self.canvas = tk.Canvas(
            self.fond_canvas,
            width=self._largeur,
            height=self._hauteur,
            bg=config.COULEUR_FOND,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack()

        self.panneau = tk.Frame(
            self.fenetre,
            width=config.LARGEUR_PANNEAU,
            bg=config.COULEUR_PANNEAU,
        )
        self.panneau.pack(side=tk.RIGHT, fill=tk.Y, padx=(6, 12), pady=10)
        self.panneau.pack_propagate(False)

        self._construire_hud()

        self.canvas.bind("<Button-1>", self.au_clic)

        self.fenetre.protocol("WM_DELETE_WINDOW", self.quitter)

        self._dessiner_fond()
        self.dessiner()
        self._centrer_fenetre()
        self._demarrer_animation()

    # -----------------------------------------------------------------
    #  Construction du HUD (panneau droit)
    # -----------------------------------------------------------------

    def _construire_hud(self):
        largeur_carte = config.LARGEUR_PANNEAU - 28

        # --- pied de panneau (réservé en premier) ---------------------
        pied = tk.Frame(self.panneau, bg=config.COULEUR_PANNEAU)
        pied.pack(side=tk.BOTTOM, fill=tk.X, padx=14, pady=(2, 8))

        self.label_son = tk.Label(
            pied,
            text="♪ Sons : ON",
            bg=config.COULEUR_PANNEAU,
            fg=config.COULEUR_SUCCES,
            font=(config.POLICE_MONO, 8, "bold"),
            cursor="hand2",
        )
        self.label_son.pack(side=tk.LEFT)
        self.label_son.bind("<Button-1>", self._basculer_son)

        tk.Label(
            pied,
            text="v2.0  •  Tkinter  •  BFS / A*",
            bg=config.COULEUR_PANNEAU,
            fg=config.COULEUR_TEXTE_DIM,
            font=(config.POLICE_MONO, 8),
        ).pack(side=tk.RIGHT)

        # --- logo -----------------------------------------------------
        self.canvas_logo = tk.Canvas(
            self.panneau, height=58, bg=config.COULEUR_PANNEAU,
            highlightthickness=0, bd=0,
        )
        self.canvas_logo.pack(fill=tk.X, padx=14, pady=(10, 2))
        self.canvas_logo.bind("<Configure>", self._dessiner_logo)

        # --- badge de niveau ------------------------------------------
        self.label_niveau = tk.Label(
            self.panneau,
            text="◆  NIVEAU 1  ·  CHEMIN FIXE",
            bg=config.COULEUR_CARTE,
            fg=config.COULEUR_ACCENT,
            font=(config.POLICE_TITRE, 9, "bold"),
            pady=5,
            bd=0,
            highlightthickness=1,
            highlightbackground=config.COULEUR_ACCENT,
            highlightcolor=config.COULEUR_ACCENT,
        )
        self.label_niveau.pack(fill=tk.X, padx=14, pady=(4, 0))

        # --- boutons --------------------------------------------------
        zone_boutons = tk.Frame(self.panneau, bg=config.COULEUR_PANNEAU)
        zone_boutons.pack(fill=tk.X, padx=14, pady=(10, 4))

        definitions = [
            ("lancer", "LANCER", self.lancer, config.COULEUR_SUCCES, "▶", True),
            ("reset", "RÉINITIALISER", self.reinitialiser, "#6FA8FF", "⟳", False),
            ("obstacles", "GÉNÉRER OBSTACLES", self.generer_obstacles, config.COULEUR_AVERTISSEMENT, "✦", False),
            ("niveau2", "NIVEAU 2 : OBSTACLES MOBILES", self.lancer_niveau2, config.COULEUR_ASTAR, "◈", False),
            ("niveau3", "NIVEAU 3 : COMPARER BFS / A*", self.comparer, config.COULEUR_ACCENT2, "⚔", False),
        ]

        self.boutons = {}
        for cle, texte, commande, couleur, icone, primaire in definitions:
            bouton = BoutonNeon(
                zone_boutons, texte, commande, couleur,
                primaire=primaire, icone=icone,
            )
            bouton.pack(fill=tk.X, pady=2)
            self.boutons[cle] = bouton

        # --- cartes de statistiques -----------------------------------
        zone_stats = tk.Frame(self.panneau, bg=config.COULEUR_PANNEAU)
        zone_stats.pack(fill=tk.X, padx=14, pady=(6, 2))

        self.label_explores, carte = self._creer_carte_stat(zone_stats, "Cases explorées : 0")
        carte.pack(fill=tk.X, pady=3)
        self.label_longueur, carte = self._creer_carte_stat(zone_stats, "Longueur du chemin : 0")
        carte.pack(fill=tk.X, pady=3)
        self.label_temps, carte = self._creer_carte_stat(zone_stats, "Temps : 0.000000 s")
        carte.pack(fill=tk.X, pady=3)

        # --- barre de progression -------------------------------------
        self.canvas_progression = tk.Canvas(
            self.panneau, height=44, bg=config.COULEUR_PANNEAU,
            highlightthickness=0, bd=0, width=largeur_carte,
        )
        self.canvas_progression.pack(fill=tk.X, padx=14, pady=(6, 2))

        # --- carte de statut / résultat -------------------------------
        carte_resultat = tk.Frame(
            self.panneau, bg=config.COULEUR_CARTE,
            highlightbackground=config.COULEUR_CARTE_BORD,
            highlightthickness=1, padx=10, pady=8,
        )
        carte_resultat.pack(fill=tk.X, padx=14, pady=(2, 4))

        self.label_resultat = tk.Label(
            carte_resultat,
            text="En attente...",
            font=(config.POLICE_MONO, 9),
            bg=config.COULEUR_CARTE,
            fg=config.COULEUR_ACCENT,
            wraplength=largeur_carte - 22,
            justify="left",
            anchor="w",
        )
        self.label_resultat.pack(fill=tk.X)

        # --- légende --------------------------------------------------
        self.canvas_legende = tk.Canvas(
            self.panneau, height=54, width=largeur_carte,
            bg=config.COULEUR_PANNEAU, highlightthickness=0, bd=0,
        )
        self.canvas_legende.pack(padx=14, pady=(2, 2), anchor="w")
        self._dessiner_legende()

        tk.Label(
            self.panneau,
            text="Astuce : clique sur une case de la grille pour ajouter ou retirer un obstacle.",
            bg=config.COULEUR_PANNEAU,
            fg="#5B6F95",
            font=(config.POLICE_MONO, 8),
            wraplength=largeur_carte,
            justify="left",
            anchor="w",
        ).pack(fill=tk.X, padx=14, pady=(6, 0))

        self._dessiner_progression()

    def _creer_carte_stat(self, parent, texte_initial):
        carte = tk.Frame(
            parent, bg=config.COULEUR_CARTE,
            highlightbackground=config.COULEUR_CARTE_BORD,
            highlightthickness=1, padx=10, pady=5,
        )
        etiquette = tk.Label(
            carte,
            text=texte_initial,
            bg=config.COULEUR_CARTE,
            fg=config.COULEUR_TEXTE,
            font=(config.POLICE_MONO, 10, "bold"),
            anchor="w",
        )
        etiquette.pack(fill=tk.X)
        return etiquette, carte

    def _dessiner_logo(self, event=None):
        c = self.canvas_logo
        c.delete("all")
        w = max(c.winfo_width(), 260)

        taille = 20
        police = tkfont.Font(family=config.POLICE_TITRE, size=taille, weight="bold")
        m_robot = police.measure("ROBOT ")
        m_tout = police.measure("ROBOT NAVIGATEUR")
        if 4 + m_tout + 12 + 30 > w:
            taille = 16
            police = tkfont.Font(family=config.POLICE_TITRE, size=taille, weight="bold")
            m_robot = police.measure("ROBOT ")
            m_tout = police.measure("ROBOT NAVIGATEUR")

        # halo (copies décalées)
        for dx, dy in ((2, 2), (-1, 1), (1, -1)):
            c.create_text(4 + dx, 19 + dy, text="ROBOT", anchor="w", font=police, fill="#0B3B55")
            c.create_text(4 + m_robot + dx, 19 + dy, text="NAVIGATEUR", anchor="w", font=police, fill="#0B3B55")

        c.create_text(4, 19, text="ROBOT", anchor="w", font=police, fill=config.COULEUR_TEXTE)
        c.create_text(4 + m_robot, 19, text="NAVIGATEUR", anchor="w", font=police, fill=config.COULEUR_ACCENT)

        # badge V2
        bx = 4 + m_tout + 10
        _rect_arrondi(c, bx, 7, bx + 30, 25, 6, fill=config.COULEUR_ACCENT2, outline="")
        c.create_text(bx + 15, 16, text="V2", font=(config.POLICE_TITRE, 9, "bold"), fill="#FFFFFF")

        # sous-titre
        c.create_text(4, 39, text="NEON GRID  •  BFS / A*  •  60 × 60", anchor="w",
                      font=(config.POLICE_MONO, 8, "bold"), fill=config.COULEUR_TEXTE_DIM)

        # séparateur
        c.create_line(4, 51, w - 2, 51, fill=config.COULEUR_CARTE_BORD)
        c.create_line(4, 51, 96, 51, fill=config.COULEUR_ACCENT, width=2)

    def _dessiner_legende(self):
        c = self.canvas_legende
        c.delete("all")
        w = config.LARGEUR_PANNEAU - 28
        col_w = w / 3.0
        entrees = [
            ("BFS", config.COULEUR_BFS, "trait", 0, 0),
            ("A*", config.COULEUR_ASTAR, "trait", 1, 0),
            ("Chemin", config.COULEUR_CHEMIN, "trait", 2, 0),
            ("Obstacle", config.COULEUR_OBSTACLE, "carre", 0, 1),
            ("Arrivée", config.COULEUR_ARRIVEE, "losange", 1, 1),
            ("Robot", config.COULEUR_ROBOT, "rond", 2, 1),
        ]
        for nom, couleur, forme, col, lig in entrees:
            x0 = col * col_w
            y = 14 + lig * 24
            if forme == "trait":
                c.create_line(x0 + 2, y, x0 + 15, y, fill=couleur, width=3)
            elif forme == "carre":
                c.create_rectangle(x0 + 4, y - 4, x0 + 12, y + 4, fill=config.COULEUR_OBSTACLE_FOND,
                                   outline=couleur, width=1)
            elif forme == "losange":
                c.create_polygon(x0 + 8, y - 5, x0 + 13, y, x0 + 8, y + 5, x0 + 3, y, fill=couleur, outline="")
            else:
                c.create_oval(x0 + 3, y - 5, x0 + 13, y + 5, fill=couleur, outline="")
            c.create_text(x0 + 20, y, text=nom, anchor="w",
                          font=(config.POLICE_MONO, 8, "bold"), fill=config.COULEUR_TEXTE_DIM)

    # -----------------------------------------------------------------
    #  HUD : statut, niveau, sons, progression
    # -----------------------------------------------------------------

    def _statut(self, texte, type_="info"):
        couleurs = {
            "info": config.COULEUR_ACCENT,
            "succes": config.COULEUR_SUCCES,
            "alerte": config.COULEUR_AVERTISSEMENT,
            "danger": config.COULEUR_DANGER,
            "niveau3": config.COULEUR_ACCENT2,
            "neutre": config.COULEUR_TEXTE_DIM,
        }
        self.label_resultat.config(text=texte, fg=couleurs.get(type_, config.COULEUR_ACCENT))

    def _reinitialiser_chrono(self):
        self._pas_parcourus = 0
        self._t_debut_trajet = None
        self._duree_trajet = 0.0

    def _maj_niveau(self, texte, couleur):
        self.label_niveau.config(text=texte, fg=couleur,
                                 highlightbackground=couleur, highlightcolor=couleur)

    def _activer_bouton(self, cle):
        for nom, bouton in self.boutons.items():
            bouton.set_actif(nom == cle)

    def _basculer_son(self, event=None):
        self.sons_actifs = not self.sons_actifs
        if self.sons_actifs:
            self.label_son.config(text="♪ Sons : ON", fg=config.COULEUR_SUCCES)
            self._jouer_son("clic")
        else:
            self.label_son.config(text="♪ Sons : OFF", fg=config.COULEUR_TEXTE_DIM)

    def _jouer_son(self, nom):
        if not (config.SONS_ACTIFS and self.sons_actifs and _SONS_DISPONIBLES):
            return

        sequences = {
            "clic": [(880, 28)],
            "obstacle": [(300, 40)],
            "effacer": [(520, 32)],
            "depart": [(523, 55), (659, 55), (784, 85)],
            "succes": [(523, 50), (659, 50), (784, 50), (1047, 130)],
            "echec": [(220, 90), (165, 130)],
            "comparaison": [(440, 45), (660, 65)],
            "victoire": [(523, 65), (659, 65), (784, 65), (1047, 80), (1319, 190)],
        }

        sequence = sequences.get(nom)
        if not sequence:
            return

        if not self._son_verrou.acquire(blocking=False):
            return

        def jouer():
            try:
                for frequence, duree in sequence:
                    winsound.Beep(int(frequence), int(duree))
            except Exception:
                pass
            finally:
                self._son_verrou.release()

        threading.Thread(target=jouer, daemon=True).start()

    def _calculer_progression(self):
        # Niveau 1 : le chemin est tracé d'un coup -> 100 %.
        if self.robot is None:
            return 1.0 if (self.chemin and len(self.chemin) > 1) else 0.0

        # Niveaux 2 / 3 : part du trajet déjà couverte (distance de Manhattan
        # restante jusqu'à l'arrivée). Le chemin étant recalculé à chaque pas,
        # on ne peut pas se baser sur l'indice du robot dans le chemin courant.
        distance = (
            abs(self.robot[0] - self.grille.arrivee[0])
            + abs(self.robot[1] - self.grille.arrivee[1])
        )
        distance_max = max(1, (self.grille.lignes - 1) + (self.grille.colonnes - 1))
        return max(0.0, min(1.0, 1.0 - distance / distance_max))

    def _dessiner_progression(self):
        c = self.canvas_progression
        c.delete("all")
        w = config.LARGEUR_PANNEAU - 28
        p = max(0.0, min(1.0, self._progression))

        c.create_text(2, 8, text="PROGRESSION", anchor="w",
                      font=(config.POLICE_TITRE, 8, "bold"), fill=config.COULEUR_TEXTE_DIM)
        c.create_text(w - 2, 8, text="%3d %%" % int(round(p * 100)), anchor="e",
                      font=(config.POLICE_MONO, 9, "bold"), fill=config.COULEUR_ACCENT)

        _rect_arrondi(c, 2, 20, w - 2, 38, 8, fill=config.COULEUR_CARTE,
                      outline=config.COULEUR_CARTE_BORD, width=1)

        if p > 0.005:
            x2 = min(w - 4, 2 + max(16, (w - 4) * p))
            couleur = melanger(config.COULEUR_ACCENT, config.COULEUR_SUCCES, p)
            _rect_arrondi(c, 4, 22, x2, 36, 6, fill=couleur, outline="")
            if x2 > 18:
                c.create_line(9, 25, x2 - 5, 25, fill=eclaircir(couleur, 0.55), width=1)
        else:
            for i in range(5):
                x = 9 + i * 6
                c.create_oval(x - 1.5, 27.5, x + 1.5, 30.5, fill=config.COULEUR_CARTE_BORD, outline="")

    # -----------------------------------------------------------------
    #  Géométrie
    # -----------------------------------------------------------------

    def case_depuis_pixels(self, x, y):

        if x < config.MARGE or y < config.MARGE:
            return None

        if x >= config.MARGE + self.grille.colonnes * config.TAILLE_CASE:
            return None

        if y >= config.MARGE + self.grille.lignes * config.TAILLE_CASE:
            return None

        colonne = (x - config.MARGE) // config.TAILLE_CASE
        ligne = (y - config.MARGE) // config.TAILLE_CASE

        return (ligne, colonne)

    def _centre_case(self, case):
        ligne, colonne = case
        return (
            config.MARGE + colonne * config.TAILLE_CASE + config.TAILLE_CASE / 2.0,
            config.MARGE + ligne * config.TAILLE_CASE + config.TAILLE_CASE / 2.0,
        )

    def _rect_case(self, case, retrait=0.0):
        ligne, colonne = case
        x1 = config.MARGE + colonne * config.TAILLE_CASE + retrait
        y1 = config.MARGE + ligne * config.TAILLE_CASE + retrait
        x2 = x1 + config.TAILLE_CASE - 2 * retrait
        y2 = y1 + config.TAILLE_CASE - 2 * retrait
        return x1, y1, x2, y2

    # -----------------------------------------------------------------
    #  Interactions (logique identique à la v1)
    # -----------------------------------------------------------------

    def au_clic(self, event):

        case = self.case_depuis_pixels(event.x, event.y)

        if case is None:
            return

        if case == self.grille.depart or case == self.grille.arrivee:
            return

        if case == self.robot:
            return

        self._accueil = False

        if case in self.grille.obstacles:
            self.grille.retirer_obstacle(case)
            self._jouer_son("effacer")
        else:
            self.grille.ajouter_obstacle(case)
            self._jouer_son("obstacle")

        if not self.niveau3_comparaison_active and not self.niveau3_actif:

            self.chemin = None
            self.chemin_bfs = None
            self.chemin_astar = None

            self.niveau3_prepare = False

        self.nb_explores = 0
        self.longueur_chemin = 0
        self.temps = 0

        self._statut("Environnement modifié !", "info")

        self.mettre_a_jour_mesures()
        self.dessiner()

    def lancer(self):

        if self.niveau3_actif:
            return

        if self.robot == self.grille.arrivee:
            self._statut("Robot arrivé", "succes")
            return

        self._accueil = False

        if self.niveau3_prepare:

            if self.id_after is not None:
                self.fenetre.after_cancel(self.id_after)
                self.id_after = None

            self.niveau3_comparaison_active = False
            self.niveau3_prepare = False
            self.niveau3_actif = True

            self.niveau2_actif = False
            self.robot_demarre = True

            self.chemin_bfs = None

            self.robot = self.grille.depart
            self.tick = 0

            self.chemin = None
            self._reinitialiser_chrono()

            self._statut("Robot en route avec A*...", "niveau3")
            self._maj_niveau("◆  NIVEAU 3  ·  ROBOT EN ROUTE (A*)", config.COULEUR_ASTAR)
            self._activer_bouton("niveau3")
            self._jouer_son("depart")

            self.dessiner()

            self.pas_niveau3()
            return

        if self.niveau2_actif:
            self.robot_demarre = True
            self._statut("Robot en route...", "info")
            self._maj_niveau("◆  NIVEAU 2  ·  ROBOT EN ROUTE", config.COULEUR_ASTAR)
            self._activer_bouton("niveau2")
            self._jouer_son("depart")
            self._reinitialiser_chrono()
            return

        resultat = mesurer_recherche_limitee(
            bfs_limite_temps,
            self.grille,
            self.grille.depart,
            self.grille.arrivee,
            config.LIMITE_TEMPS
        )

        self.chemin = resultat["chemin"]
        self.nb_explores = resultat["explores"]
        self.longueur_chemin = resultat["longueur"]
        self.temps = resultat["temps"]

        self._maj_niveau("◆  NIVEAU 1  ·  CHEMIN FIXE", config.COULEUR_ACCENT)
        self._activer_bouton("lancer")

        if resultat["statut"] == "trouve":
            self._statut("Chemin trouvé", "succes")
            self._jouer_son("succes")
            x, y = self._centre_case(self.grille.arrivee)
            self._spawn_burst(x, y, [config.COULEUR_CHEMIN, config.COULEUR_ARRIVEE],
                              nb=18, vitesse=75, duree=0.65, gravite=70, taille=1.8,
                              vers_centre=True)

        elif resultat["statut"] == "temps_depasse":
            self._statut("Limite de temps dépassée", "alerte")
            self._jouer_son("echec")

        else:
            self._statut("Aucun chemin trouvé", "danger")
            self._jouer_son("echec")

        self.mettre_a_jour_mesures()
        self.dessiner()

    def deplacer_obstacles(self):

        self.tick += 1

        intervalle = max(
            1,
            config.INTERVALLE_OBSTACLES_MS // config.DELAI_ANIMATION_MS
        )

        if self.tick % intervalle == 0:

            for obs in list(self.grille.obstacles):

                if random.random() < config.PROBA_DEPLACEMENT:

                    dl, dc = random.choice([
                        (-1, 0), (1, 0), (0, -1), (0, 1)
                    ])

                    nouvelle = (
                        obs[0] + dl,
                        obs[1] + dc
                    )

                    if (
                        self.grille.est_libre(nouvelle)
                        and nouvelle not in (
                            self.robot,
                            self.grille.depart,
                            self.grille.arrivee
                        )
                    ):

                        self.grille.retirer_obstacle(obs)
                        self.grille.ajouter_obstacle(nouvelle)

    def lancer_niveau2(self):

        if self.niveau2_actif:
            return

        if self.id_after is not None:
            self.fenetre.after_cancel(self.id_after)
            self.id_after = None

        self.niveau3_prepare = False
        self.niveau3_actif = False
        self.niveau3_comparaison_active = False

        self.chemin_bfs = None
        self.chemin_astar = None
        self.chemin = None

        self.robot = self.grille.depart
        self.robot_demarre = False
        self.niveau2_actif = True

        self.tick = 0
        self.nb_explores = 0
        self.temps = 0
        self.longueur_chemin = 0
        self._reinitialiser_chrono()

        self._accueil = False
        self._maj_niveau("◆  NIVEAU 2  ·  OBSTACLES MOBILES", config.COULEUR_ASTAR)
        self._activer_bouton("niveau2")
        self._statut("Clique sur Lancer", "info")
        self._jouer_son("comparaison")

        self.mettre_a_jour_mesures()
        self.pas()

    def comparer(self):

        if self.id_after is not None:
            self.fenetre.after_cancel(self.id_after)
            self.id_after = None

        self.niveau2_actif = False
        self.niveau3_actif = False
        self.niveau3_prepare = True

        self.robot_demarre = False
        self.robot = None

        self.chemin = None
        self.chemin_bfs = None
        self.chemin_astar = None

        self.nb_explores = 0
        self.longueur_chemin = 0
        self.temps = 0

        self.tick = 0

        self.niveau3_comparaison_active = True
        self._reinitialiser_chrono()

        self._accueil = False
        self._maj_niveau("◆  NIVEAU 3  ·  COMPARAISON BFS / A*", config.COULEUR_ACCENT2)
        self._activer_bouton("niveau3")
        self._statut("Comparaison dynamique BFS / A*...", "niveau3")
        self._jouer_son("comparaison")

        self.mettre_a_jour_mesures()
        self.pas_comparaison()

    def pas_comparaison(self):

        if not self.niveau3_comparaison_active:
            self.id_after = None
            return

        self.deplacer_obstacles()

        resultat_bfs = mesurer_recherche_limitee(
            bfs_limite_temps,
            self.grille,
            self.grille.depart,
            self.grille.arrivee,
            config.LIMITE_TEMPS
        )

        resultat_astar = mesurer_recherche_limitee(
            astar_limite_temps,
            self.grille,
            self.grille.depart,
            self.grille.arrivee,
            config.LIMITE_TEMPS
        )

        self.chemin_bfs = resultat_bfs["chemin"]
        self.chemin_astar = resultat_astar["chemin"]

        self.nb_explores = resultat_astar["explores"]
        self.longueur_chemin = resultat_astar["longueur"]
        self.temps = resultat_astar["temps"]

        message = (
            f"BFS : {resultat_bfs['temps']:.6f} s | "
            f"{resultat_bfs['explores']} cases | "
            f"Longueur : {resultat_bfs['longueur']} | "
            f"{resultat_bfs['statut']}\n"
            f"A* : {resultat_astar['temps']:.6f} s | "
            f"{resultat_astar['explores']} cases | "
            f"Longueur : {resultat_astar['longueur']} | "
            f"{resultat_astar['statut']}\n"
            f"Comparaison en cours...\n"
            f"Cliquez sur Lancer pour démarrer A*."
        )

        self._statut(message, "info")
        self._maj_niveau("◆  NIVEAU 3  ·  COMPARAISON BFS / A*", config.COULEUR_ACCENT2)

        self.mettre_a_jour_mesures()
        self.dessiner()

        self.id_after = self.fenetre.after(
            config.DELAI_ANIMATION_MS,
            self.pas_comparaison
        )

    def pas_niveau3(self):

        if self.robot == self.grille.arrivee:

            self._statut("Robot arrivé avec A* !", "succes")
            self._maj_niveau("◆  NIVEAU 3  ·  MISSION ACCOMPLIE", config.COULEUR_SUCCES)

            self.niveau3_actif = False
            self.robot_demarre = False

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = None
            return

        self.deplacer_obstacles()

        resultat = mesurer_recherche_limitee(
            astar_limite_temps,
            self.grille,
            self.robot,
            self.grille.arrivee,
            config.LIMITE_TEMPS
        )

        self.chemin_astar = resultat["chemin"]
        self.chemin = None
        self.chemin_bfs = None

        self.nb_explores += resultat["explores"]
        self.temps = resultat["temps"]

        if resultat["statut"] == "temps_depasse":

            self.longueur_chemin = 0

            self._statut("Limite de temps dépassée, nouvelle recherche A*...", "alerte")

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = self.fenetre.after(
                config.DELAI_ANIMATION_MS,
                self.pas_niveau3
            )
            return

        if self.chemin_astar is None:

            self.longueur_chemin = 0

            self._statut("Bloqué temporairement, recherche A*...", "alerte")

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = self.fenetre.after(
                config.DELAI_ANIMATION_MS,
                self.pas_niveau3
            )
            return

        self.longueur_chemin = len(self.chemin_astar) - 1

        if len(self.chemin_astar) >= 2:

            prochaine_case = self.chemin_astar[1]

            if self.grille.est_libre(prochaine_case):
                self.robot = prochaine_case

        if self.robot == self.grille.arrivee:

            self._statut("Robot arrivé avec A* !", "succes")
            self._maj_niveau("◆  NIVEAU 3  ·  MISSION ACCOMPLIE", config.COULEUR_SUCCES)

            self.niveau3_actif = False
            self.robot_demarre = False

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = None
            return

        self._statut("Robot en route avec A*...", "niveau3")

        self.mettre_a_jour_mesures()
        self.dessiner()

        self.id_after = self.fenetre.after(
            config.DELAI_ANIMATION_MS,
            self.pas_niveau3
        )

    def reinitialiser(self):

        self.grille.obstacles.clear()

        self.chemin = None
        self.chemin_bfs = None
        self.chemin_astar = None

        self.nb_explores = 0
        self.longueur_chemin = 0

        if self.id_after is not None:
            self.fenetre.after_cancel(self.id_after)
            self.id_after = None

        self.robot = None

        self.niveau2_actif = False
        self.niveau3_actif = False
        self.niveau3_prepare = False
        self.niveau3_comparaison_active = False

        self.robot_demarre = False

        self.tick = 0
        self._reinitialiser_chrono()

        self._accueil = True
        self._maj_niveau("◆  NIVEAU 1  ·  CHEMIN FIXE", config.COULEUR_ACCENT)
        self._activer_bouton(None)
        self._statut("En attente...", "neutre")
        self._jouer_son("effacer")

        self.temps = 0

        self.mettre_a_jour_mesures()
        self.dessiner()

    def mettre_a_jour_mesures(self):

        self.label_explores.config(
            text=f"Cases explorées : {self.nb_explores}"
        )

        self.label_longueur.config(
            text=f"Longueur du chemin : {self.longueur_chemin}"
        )

        self.label_temps.config(
            text=f"Temps : {self.temps:.6f} s"
        )

        self._progression = self._calculer_progression()
        self._dessiner_progression()

    # -----------------------------------------------------------------
    #  Rendu : fond statique
    # -----------------------------------------------------------------

    def _dessiner_fond(self):

        c = self.canvas
        c.delete("all")

        x0 = config.MARGE
        y0 = config.MARGE
        x1 = x0 + self.grille.colonnes * config.TAILLE_CASE
        y1 = y0 + self.grille.lignes * config.TAILLE_CASE

        # bandes horizontales très discrètes (profondeur)
        for ligne in range(self.grille.lignes):
            if ligne % 2 == 0:
                yy = y0 + ligne * config.TAILLE_CASE
                c.create_rectangle(x0, yy, x1, yy + config.TAILLE_CASE,
                                   fill=config.COULEUR_CASE_ALTERNEE, outline="", tags="fond")

        # lignes de la grille
        for i in range(self.grille.colonnes + 1):
            x = x0 + i * config.TAILLE_CASE
            couleur = config.COULEUR_LIGNES_FORTE if i % 10 == 0 else config.COULEUR_LIGNES
            c.create_line(x, y0, x, y1, fill=couleur, tags="fond")
        for j in range(self.grille.lignes + 1):
            y = y0 + j * config.TAILLE_CASE
            couleur = config.COULEUR_LIGNES_FORTE if j % 10 == 0 else config.COULEUR_LIGNES
            c.create_line(x0, y, x1, y, fill=couleur, tags="fond")

        # cadre extérieur
        c.create_rectangle(x0, y0, x1, y1, outline=config.COULEUR_BORD_GRILLE, tags="fond")

        # coins HUD néon
        m = 6
        lg = 13
        coins = (
            (x0 - m, y0 - m, 1, 1),
            (x1 + m, y0 - m, -1, 1),
            (x0 - m, y1 + m, 1, -1),
            (x1 + m, y1 + m, -1, -1),
        )
        for cx, cy, sx, sy in coins:
            c.create_line(cx, cy, cx + sx * lg, cy, fill=config.COULEUR_ACCENT, width=2, tags="fond")
            c.create_line(cx, cy, cx, cy + sy * lg, fill=config.COULEUR_ACCENT, width=2, tags="fond")
            c.create_line(cx, cy, cx + sx * 4, cy, fill="#FFFFFF", width=2, tags="fond")

    # -----------------------------------------------------------------
    #  Rendu : synchronisation de l'état logique → visuel
    # -----------------------------------------------------------------

    def _sync_obstacles(self, t):

        actuels = set(self.grille.obstacles)

        if self._obstacles_vus is None:
            self._obstacles_vus = set()

        precedent = self._obstacles_vus
        ajoutes = actuels - precedent
        retires = precedent - actuels

        for case in retires:
            for item in self._items_obstacles.pop(case, ()):
                self.canvas.delete(item)

        for case in ajoutes:
            self._items_obstacles[case] = self._creer_items_obstacle(case)

        total = len(ajoutes) + len(retires)

        if total and precedent:
            if total <= 24:
                for case in list(ajoutes)[:12]:
                    x, y = self._centre_case(case)
                    self._spawn_burst(x, y, [config.COULEUR_OBSTACLE, config.COULEUR_ACCENT],
                                      nb=3, vitesse=48, duree=0.35, gravite=0, taille=1.5)
                for case in list(retires)[:12]:
                    x, y = self._centre_case(case)
                    self._spawn_burst(x, y, [config.COULEUR_ACCENT2, "#FFD1EC"],
                                      nb=3, vitesse=48, duree=0.35, gravite=0, taille=1.5)
            else:
                melange = list(ajoutes | retires)
                for case in random.sample(melange, min(16, len(melange))):
                    x, y = self._centre_case(case)
                    self._spawn_burst(x, y, [config.COULEUR_OBSTACLE, config.COULEUR_ACCENT],
                                      nb=2, vitesse=58, duree=0.4, gravite=0, taille=1.4)

        self._obstacles_vus = actuels

    def _creer_items_obstacle(self, case):

        x1, y1, x2, y2 = self._rect_case(case)
        bord = config.COULEUR_OBSTACLE
        c = self.canvas

        item1 = c.create_rectangle(
            x1 + 1, y1 + 1, x2 - 1, y2 - 1,
            fill=config.COULEUR_OBSTACLE_FOND, outline=bord, width=1,
            tags="obstacle",
        )
        item2 = c.create_line(
            x1 + 2.6, y1 + 2.6, x2 - 2.6, y1 + 2.6,
            fill=config.COULEUR_OBSTACLE_HAUT, width=1,
            tags="obstacle",
        )
        item3 = c.create_rectangle(
            x1 + 4.6, y1 + 5.0, x2 - 4.6, y2 - 4.6,
            fill="", outline=melanger(bord, config.COULEUR_FOND, 0.5), width=1,
            tags="obstacle",
        )
        return (item1, item2, item3)

    def _sync_etat(self, t):

        self._sync_obstacles(t)

        # --- robot : suivi de case + tween de déplacement ------------
        cible = self.robot if self.robot is not None else self.grille.depart

        if self._robot_case is None:
            self._robot_case = cible
            self._robot_px = self._centre_case(cible)
            self._robot_anim = None

        elif cible != self._robot_case:
            precedent = self._robot_case
            self._robot_case = cible
            distance = abs(cible[0] - precedent[0]) + abs(cible[1] - precedent[1])

            if self.robot is None or distance != 1:
                self._robot_px = self._centre_case(cible)
                self._robot_anim = None
                self._regard = (0.0, 0.0)
            else:
                self._robot_anim = {
                    "depart": self._robot_px,
                    "arrivee": self._centre_case(cible),
                    "t0": t,
                    "duree": max(0.001, config.ROBOT_TWEEN_MS / 1000.0),
                }
                self._regard = (float(cible[1] - precedent[1]), float(cible[0] - precedent[0]))
                # compteur de trajet (affichage)
                self._pas_parcourus += 1
                if self._t_debut_trajet is None:
                    self._t_debut_trajet = t

        # --- détection d'arrivée (overlay victoire) -------------------
        est_arrive = self.robot is not None and self.robot == self.grille.arrivee

        if est_arrive and not self._etait_arrive:
            self._victoire_t = t
            if self._t_debut_trajet is not None:
                self._duree_trajet = max(0.0, t - self._t_debut_trajet)

            x, y = self._centre_case(self.grille.arrivee)
            self._spawn_burst(
                x, y,
                [config.COULEUR_SUCCES, config.COULEUR_ACCENT, config.COULEUR_ACCENT2,
                 config.COULEUR_AVERTISSEMENT, config.COULEUR_BFS, config.COULEUR_ASTAR],
                nb=90, vitesse=235, duree=1.55, gravite=380, taille=2.5, vers_centre=True,
            )
            self._jouer_son("victoire")

        elif not est_arrive:
            self._victoire_t = None

        self._etait_arrive = est_arrive

    # -----------------------------------------------------------------
    #  Rendu : chemins (statiques) + impulsions animées
    # -----------------------------------------------------------------

    def _chemins_actifs(self):
        resultat = []
        if self.chemin:
            resultat.append((self.chemin, config.COULEUR_CHEMIN, config.EPAISSEUR_CHEMIN, False))
        if self.chemin_bfs:
            resultat.append((self.chemin_bfs, config.COULEUR_BFS, 2, True))
        if self.chemin_astar:
            resultat.append((self.chemin_astar, config.COULEUR_ASTAR, 2, True))
        return resultat

    def _dessiner_chemins(self):

        c = self.canvas
        c.delete("chemin")

        # ordre de dessin : BFS, A*, puis chemin courant au-dessus
        for chemin, couleur, largeur, pointilles in reversed(self._chemins_actifs()):
            if len(chemin) < 2:
                continue

            points = []
            for case in chemin:
                x, y = self._centre_case(case)
                points.extend((x, y))

            halo = melanger(couleur, config.COULEUR_FOND, 0.72)
            c.create_line(*points, fill=halo, width=largeur + 6,
                          capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="chemin")

            if pointilles:
                c.create_line(*points, fill=melanger(couleur, config.COULEUR_FOND, 0.3),
                              width=largeur + 1, tags="chemin")
                c.create_line(*points, fill=couleur, width=largeur,
                              dash=(4, 3), tags="chemin")
            else:
                c.create_line(*points, fill=couleur, width=largeur,
                              capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="chemin")

    def _dessiner_pulses(self, t):

        c = self.canvas

        for chemin, couleur, largeur, pointilles in self._chemins_actifs():
            if len(chemin) < 2:
                continue

            points = [self._centre_case(case) for case in chemin]
            cumul = [0.0]
            for i in range(1, len(points)):
                dx = points[i][0] - points[i - 1][0]
                dy = points[i][1] - points[i - 1][1]
                cumul.append(cumul[-1] + math.hypot(dx, dy))

            total = cumul[-1]
            if total <= 0:
                continue

            nb = max(1, min(16, int(total / 70) + 1))
            phase = (t * config.VITESSE_PULSES) % 1.0

            for k in range(nb):
                s = ((k + phase) / nb) * total
                i = bisect.bisect_right(cumul, s) - 1
                i = max(0, min(i, len(points) - 2))
                segment = cumul[i + 1] - cumul[i]
                f = 0.0 if segment <= 0 else (s - cumul[i]) / segment
                x = points[i][0] + (points[i + 1][0] - points[i][0]) * f
                y = points[i][1] + (points[i + 1][1] - points[i][1]) * f

                c.create_oval(x - 3.6, y - 3.6, x + 3.6, y + 3.6,
                              outline=melanger(couleur, config.COULEUR_FOND, 0.45),
                              width=1.4, tags="dyn")
                c.create_oval(x - 1.8, y - 1.8, x + 1.8, y + 1.8,
                              fill=eclaircir(couleur, 0.6), outline="", tags="dyn")

    # -----------------------------------------------------------------
    #  Rendu : éléments animés (recalculés à chaque frame)
    # -----------------------------------------------------------------

    def _dessiner_depart(self, t):

        cx, cy = self._centre_case(self.grille.depart)
        r = 5.2 + 0.4 * math.sin(t * 3.0)
        vert = config.COULEUR_DEPART

        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                outline=melanger(vert, config.COULEUR_FOND, 0.45),
                                width=1.2, tags="dyn")
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            self.canvas.create_line(cx + dx * 5.8, cy + dy * 5.8,
                                    cx + dx * 7.4, cy + dy * 7.4,
                                    fill=melanger(vert, config.COULEUR_FOND, 0.3),
                                    width=1, tags="dyn")

    def _dessiner_arrivee(self, t):

        c = self.canvas
        cx, cy = self._centre_case(self.grille.arrivee)
        or_ = config.COULEUR_ARRIVEE

        # halo doux
        r_halo = 5.0 + 0.8 * math.sin(t * 4.0)
        c.create_oval(cx - r_halo, cy - r_halo, cx + r_halo, cy + r_halo,
                      fill=melanger(or_, config.COULEUR_FOND, 0.76), outline="", tags="dyn")

        # ondes concentriques
        for k in range(3):
            p = ((t * 0.9) + k / 3.0) % 1.0
            r = 4.5 + p * 9.5
            c.create_oval(cx - r, cy - r, cx + r, cy + r,
                          outline=melanger(or_, config.COULEUR_FOND, 0.25 + 0.72 * p),
                          width=1.4, tags="dyn")

        # diamant central qui bat
        r = 3.7 + 0.45 * math.sin(t * 5.0)
        c.create_polygon(cx, cy - r - 1.5, cx + r + 1.5, cy, cx, cy + r + 1.5, cx - r - 1.5, cy,
                         fill=or_, outline="#FFF3CF", width=1, tags="dyn")
        c.create_polygon(cx, cy - r * 0.45, cx + r * 0.45, cy, cx, cy + r * 0.45, cx - r * 0.45, cy,
                         fill="#FFFFFF", outline="", tags="dyn")

    def _dessiner_robot(self, t):

        if self._robot_px is None:
            return

        c = self.canvas
        cx, cy = self._robot_px
        couleur = config.COULEUR_ROBOT

        # halo pulsant
        pulse = 0.5 + 0.5 * math.sin(t * 6.0)
        r_halo = 8.0 + 1.4 * pulse
        c.create_oval(cx - r_halo, cy - r_halo, cx + r_halo, cy + r_halo,
                      outline=melanger(couleur, config.COULEUR_FOND, 0.42), width=1.2, tags="dyn")
        c.create_oval(cx - 6.6, cy - 6.6, cx + 6.6, cy + 6.6,
                      outline=melanger(couleur, config.COULEUR_FOND, 0.62), width=2.4, tags="dyn")

        # flamme du propulseur pendant le déplacement
        if self._robot_anim is not None:
            flamme = 2.2 + 1.6 * (0.5 + 0.5 * math.sin(t * 42.0))
            fx, fy = cx, cy + 5.6
            c.create_polygon(fx - 2.3, fy - 0.8, fx + 2.3, fy - 0.8, fx, fy + flamme + 1.2,
                             fill=config.COULEUR_AVERTISSEMENT, outline="", tags="dyn")
            c.create_polygon(fx - 1.1, fy - 0.8, fx + 1.1, fy - 0.8, fx, fy + flamme * 0.55,
                             fill="#FFFFFF", outline="", tags="dyn")

        # corps
        _rect_arrondi(c, cx - 4.7, cy - 4.4, cx + 4.7, cy + 4.4, 2.7,
                      fill="#0E2B45", outline=couleur, width=1.6, tags="dyn")

        # visière
        _rect_arrondi(c, cx - 3.3, cy - 2.7, cx + 3.3, cy + 0.7, 1.5,
                      fill="#04121E", outline="", tags="dyn")

        # yeux (regard orienté vers le déplacement)
        dx, dy = self._regard
        ex1 = cx - 1.35 + dx * 0.75
        ex2 = cx + 1.35 + dx * 0.75
        ey = cy - 1.0 + dy * 0.55
        c.create_oval(ex1 - 0.95, ey - 0.95, ex1 + 0.95, ey + 0.95,
                      fill="#B9FBFF", outline="", tags="dyn")
        c.create_oval(ex2 - 0.95, ey - 0.95, ex2 + 0.95, ey + 0.95,
                      fill="#B9FBFF", outline="", tags="dyn")

        # antenne + diode clignotante
        c.create_line(cx, cy - 4.4, cx, cy - 6.1, fill=couleur, width=1, tags="dyn")
        clignote = (int(t * 4.0) % 2 == 0)
        c.create_oval(cx - 1.05, cy - 7.5, cx + 1.05, cy - 5.4,
                      fill=config.COULEUR_ACCENT2 if clignote else "#FFD1EC",
                      outline="", tags="dyn")

    def _dessiner_victoire(self, t):

        if self._victoire_t is None:
            return

        ecoule = t - self._victoire_t
        duree = config.VICTOIRE_DUREE_S
        if ecoule < 0 or ecoule >= duree:
            return

        c = self.canvas
        entree = min(1.0, ecoule / 0.32)
        sortie = 1.0
        if ecoule > duree - 0.35:
            sortie = max(0.0, (duree - ecoule) / 0.35)

        e = max(0.05, min(1.10, _ease_out_back(entree)))

        cx = config.MARGE + self.grille.colonnes * config.TAILLE_CASE / 2.0
        cy = config.MARGE + self.grille.lignes * config.TAILLE_CASE / 2.0
        cy -= 46.0 * (1.0 - sortie)

        w = 490.0 * e
        h = 130.0 * min(e, 1.02)
        x1, y1, x2, y2 = cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0

        # ombre
        _rect_arrondi(c, x1 + 6, y1 + 8, x2 + 6, y2 + 8, 17, fill="#02060D", outline="", tags="dyn")
        # halo
        _rect_arrondi(c, x1 - 3, y1 - 3, x2 + 3, y2 + 3, 19, fill="",
                      outline=melanger(config.COULEUR_SUCCES, config.COULEUR_FOND, 0.58),
                      width=3, tags="dyn")
        # corps
        _rect_arrondi(c, x1, y1, x2, y2, 16, fill="#071426",
                      outline=config.COULEUR_SUCCES, width=2, tags="dyn")
        c.create_line(x1 + 20, y1 + 12, x2 - 20, y1 + 12,
                      fill=melanger(config.COULEUR_SUCCES, "#071426", 0.5), width=2, tags="dyn")

        if entree > 0.45 and sortie > 0.5:
            taille = max(12, int(25 * (0.55 + 0.45 * min(entree, 1.0))))
            titre = "MISSION ACCOMPLIE"
            for dx, dy in ((2, 2), (-2, 2), (2, -2), (-2, -2)):
                c.create_text(cx + dx, cy - 19 + dy, text=titre,
                              font=(config.POLICE_TITRE, taille, "bold"),
                              fill=melanger(config.COULEUR_SUCCES, "#071426", 0.68), tags="dyn")
            c.create_text(cx, cy - 19, text=titre,
                          font=(config.POLICE_TITRE, taille, "bold"),
                          fill=config.COULEUR_SUCCES, tags="dyn")
            c.create_text(cx, cy + 12, text="★  Robot arrivé à destination  ★",
                          font=(config.POLICE_MONO, 10, "bold"),
                          fill=config.COULEUR_ARRIVEE, tags="dyn")
            c.create_text(cx, cy + 36,
                          text=f"Trajet : {self._pas_parcourus} pas   •   Durée : {self._duree_trajet:.1f} s",
                          font=(config.POLICE_MONO, 8),
                          fill=config.COULEUR_TEXTE_DIM, tags="dyn")

    def _dessiner_accueil(self, t):

        c = self.canvas
        cx = config.MARGE + self.grille.colonnes * config.TAILLE_CASE / 2.0
        cy = config.MARGE + self.grille.lignes * config.TAILLE_CASE / 2.0
        w, h = 510.0, 170.0
        x1, y1, x2, y2 = cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0

        p = 0.5 + 0.5 * math.sin(t * 2.2)
        bord = melanger(config.COULEUR_ACCENT, "#1E4C7A", p)

        # ombre + halo + corps
        _rect_arrondi(c, x1 + 6, y1 + 8, x2 + 6, y2 + 8, 19, fill="#02060D", outline="", tags="dyn")
        _rect_arrondi(c, x1 - 3, y1 - 3, x2 + 3, y2 + 3, 21, fill="",
                      outline=melanger(config.COULEUR_ACCENT, config.COULEUR_FOND, 0.72),
                      width=3, tags="dyn")
        _rect_arrondi(c, x1, y1, x2, y2, 17, fill="#060C1C", outline=bord, width=2, tags="dyn")

        # liseré bicolore
        c.create_line(x1 + 22, y1 + 12, cx - 6, y1 + 12, fill=config.COULEUR_ACCENT, width=2, tags="dyn")
        c.create_line(cx + 6, y1 + 12, x2 - 22, y1 + 12, fill=config.COULEUR_ACCENT2, width=2, tags="dyn")

        # titre bicolore avec halo
        police = tkfont.Font(family=config.POLICE_TITRE, size=24, weight="bold")
        m_robot = police.measure("ROBOT ")
        m_tout = police.measure("ROBOT NAVIGATEUR")
        largeur_badge = 32
        total = m_tout + 12 + largeur_badge
        x0 = cx - total / 2.0
        y_titre = y1 + 50

        for dx, dy in ((2, 2), (-2, 2), (2, -2), (-2, -2)):
            c.create_text(x0 + dx, y_titre + dy, text="ROBOT", anchor="w", font=police,
                          fill="#0B3B55", tags="dyn")
            c.create_text(x0 + m_robot + dx, y_titre + dy, text="NAVIGATEUR", anchor="w", font=police,
                          fill="#0B3B55", tags="dyn")
        c.create_text(x0, y_titre, text="ROBOT", anchor="w", font=police,
                      fill=config.COULEUR_TEXTE, tags="dyn")
        c.create_text(x0 + m_robot, y_titre, text="NAVIGATEUR", anchor="w", font=police,
                      fill=config.COULEUR_ACCENT, tags="dyn")

        bx = x0 + m_tout + 10
        _rect_arrondi(c, bx, y_titre - 12, bx + largeur_badge, y_titre + 8, 7,
                      fill=config.COULEUR_ACCENT2, outline="", tags="dyn")
        c.create_text(bx + largeur_badge / 2.0, y_titre - 2, text="V2",
                      font=(config.POLICE_TITRE, 10, "bold"), fill="#FFFFFF", tags="dyn")

        # sous-titres
        c.create_text(cx, y1 + 88, text="Grille 60 × 60   •   BFS / A*   •   Évite les obstacles",
                      font=(config.POLICE_MONO, 9), fill=config.COULEUR_TEXTE_DIM, tags="dyn")

        lueur = 0.5 + 0.5 * math.sin(t * config.DUREE_ACCUEIL_BATTEMENT)
        couleur_prompt = melanger(config.COULEUR_ACCENT, "#1E4C7A", 0.55 * lueur)
        c.create_text(cx, y1 + 118, text="▶  CLIQUE SUR LANCER POUR COMMENCER",
                      font=(config.POLICE_MONO, 10, "bold"), fill=couleur_prompt, tags="dyn")

        c.create_text(cx, y1 + 146, text="Astuce : clique sur une case pour ajouter ou retirer un obstacle",
                      font=(config.POLICE_MONO, 8), fill="#5B6F95", tags="dyn")

    # -----------------------------------------------------------------
    #  Particules
    # -----------------------------------------------------------------

    def _spawn_burst(self, x, y, couleurs, nb=10, vitesse=90.0, duree=0.5,
                     gravite=140.0, taille=2.2, vers_centre=False):

        place = config.MAX_PARTICULES - len(self._particules)
        if place <= 0 or nb <= 0:
            return
        nb = min(nb, place)

        if vers_centre:
            cx = config.MARGE + self.grille.colonnes * config.TAILLE_CASE / 2.0
            cy = config.MARGE + self.grille.lignes * config.TAILLE_CASE / 2.0
            direction = math.atan2(cy - y, cx - x)
            angles = [direction + random.uniform(-1.3, 1.3) for _ in range(nb)]
        else:
            angles = [random.uniform(0.0, 2.0 * math.pi) for _ in range(nb)]

        for angle in angles:
            v = random.uniform(0.25, 1.0) * vitesse
            vx = math.cos(angle) * v
            vy = math.sin(angle) * v
            duree_p = duree * random.uniform(0.65, 1.15)
            r = taille * random.uniform(0.65, 1.35)
            couleur = random.choice(couleurs)
            item = self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                           fill=couleur, outline="", tags="particule")
            self._particules.append({
                "id": item, "x": x, "y": y, "vx": vx, "vy": vy,
                "life": duree_p, "duree": duree_p, "r": r,
                "couleur": couleur, "gravite": gravite,
            })

    def _maj_particules(self, dt):

        if not self._particules:
            return

        c = self.canvas
        vivantes = []

        for p in self._particules:
            p["life"] -= dt
            if p["life"] <= 0:
                c.delete(p["id"])
                continue

            p["vy"] += p["gravite"] * dt
            p["vx"] *= 0.985
            p["vy"] *= 0.992
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt

            ratio = max(0.0, p["life"] / p["duree"])
            r = max(0.5, p["r"] * (ratio ** 0.55))
            c.coords(p["id"], p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r)

            if ratio < 0.55:
                c.itemconfigure(p["id"], fill=melanger(p["couleur"], config.COULEUR_FOND, 1.0 - ratio / 0.55))

            vivantes.append(p)

        self._particules = vivantes

    # -----------------------------------------------------------------
    #  Dessin principal (appelé par la logique à chaque mise à jour)
    # -----------------------------------------------------------------

    def dessiner(self):

        t = time.perf_counter()

        self._sync_etat(t)
        self._dessiner_chemins()
        self._dessiner_dynamique(t)

    def _dessiner_dynamique(self, t):

        self.canvas.delete("dyn")
        self._dessiner_depart(t)
        self._dessiner_arrivee(t)
        self._dessiner_pulses(t)
        self._dessiner_robot(t)

        if self._victoire_t is not None:
            self._dessiner_victoire(t)

        if self._accueil:
            self._dessiner_accueil(t)

    # -----------------------------------------------------------------
    #  Boucle d'animation (40 FPS)
    # -----------------------------------------------------------------

    def _demarrer_animation(self):
        self._derniere_frame = time.perf_counter()
        self._boucle_animation()

    def _boucle_animation(self):

        maintenant = time.perf_counter()
        dt = min(0.08, max(0.0, maintenant - self._derniere_frame))
        self._derniere_frame = maintenant

        self._maj_animations(maintenant, dt)
        self._dessiner_dynamique(maintenant)

        self._id_anim = self.fenetre.after(config.ANIMATION_MS, self._boucle_animation)

    def _maj_animations(self, t, dt):

        anim = self._robot_anim
        if anim is not None:
            p = (t - anim["t0"]) / anim["duree"]
            if p >= 1.0:
                self._robot_px = anim["arrivee"]
                self._robot_anim = None
            else:
                p = max(0.0, p)
                e = p * p * (3.0 - 2.0 * p)          # smoothstep (départ / arrivée doux)
                depart = anim["depart"]
                arrivee = anim["arrivee"]
                self._robot_px = (
                    depart[0] + (arrivee[0] - depart[0]) * e,
                    depart[1] + (arrivee[1] - depart[1]) * e,
                )

        self._maj_particules(dt)

    # -----------------------------------------------------------------
    #  Génération d'obstacles (logique identique à la v1)
    # -----------------------------------------------------------------

    def generer_obstacles(self):

        if self.id_after is not None:
            self.fenetre.after_cancel(self.id_after)
            self.id_after = None

        self.niveau2_actif = False
        self.niveau3_actif = False
        self.niveau3_prepare = False
        self.niveau3_comparaison_active = False
        self.robot_demarre = False

        self.robot = None

        self.grille.generer_obstacles_aleatoires()

        self.chemin = None
        self.chemin_bfs = None
        self.chemin_astar = None

        self.nb_explores = 0
        self.longueur_chemin = 0
        self.temps = 0
        self._reinitialiser_chrono()

        self._accueil = False
        self._maj_niveau("◆  NIVEAU 1  ·  CHEMIN FIXE", config.COULEUR_ACCENT)
        self._activer_bouton(None)
        self._statut("Obstacles générés !", "alerte")
        self._jouer_son("obstacle")

        self.mettre_a_jour_mesures()
        self.dessiner()

    def pas(self):

        if self.robot == self.grille.arrivee:

            self._statut("Arrivé !", "succes")
            self._maj_niveau("◆  NIVEAU 2  ·  MISSION ACCOMPLIE", config.COULEUR_SUCCES)

            self.niveau2_actif = False
            self.robot_demarre = False

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = None
            return

        self.deplacer_obstacles()

        resultat = mesurer_recherche_limitee(
            bfs_limite_temps,
            self.grille,
            self.robot,
            self.grille.arrivee,
            config.LIMITE_TEMPS
        )

        self.chemin = resultat["chemin"]

        self.nb_explores += resultat["explores"]
        self.temps = resultat["temps"]

        if resultat["statut"] == "temps_depasse":

            self._statut("Limite de temps dépassée, nouvelle recherche...", "alerte")

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = self.fenetre.after(
                config.DELAI_ANIMATION_MS,
                self.pas
            )

            return

        if self.chemin is None:

            self.longueur_chemin = 0

            self._statut("Bloqué temporairement, recherche...", "alerte")

            self.mettre_a_jour_mesures()
            self.dessiner()

            self.id_after = self.fenetre.after(
                config.DELAI_ANIMATION_MS,
                self.pas
            )

            return

        self.longueur_chemin = len(self.chemin) - 1

        if self.robot_demarre:

            if len(self.chemin) >= 2:
                prochaine_case = self.chemin[1]

                if self.grille.est_libre(prochaine_case):
                    self.robot = prochaine_case

            if self.robot == self.grille.arrivee:

                self._statut("Arrivé", "succes")
                self._maj_niveau("◆  NIVEAU 2  ·  MISSION ACCOMPLIE", config.COULEUR_SUCCES)

                self.robot_demarre = False
                self.niveau2_actif = False

                self.mettre_a_jour_mesures()
                self.dessiner()

                self.id_after = None
                return

            self._statut("Robot en route...", "info")

        else:
            self._statut("Clique sur Lancer", "info")

        self.mettre_a_jour_mesures()
        self.dessiner()

        self.id_after = self.fenetre.after(
            config.DELAI_ANIMATION_MS,
            self.pas
        )

    # -----------------------------------------------------------------
    #  Fenêtre
    # -----------------------------------------------------------------

    def _centrer_fenetre(self):
        self.fenetre.update_idletasks()
        largeur = self.fenetre.winfo_reqwidth()
        hauteur = self.fenetre.winfo_reqheight()
        x = max(0, (self.fenetre.winfo_screenwidth() - largeur) // 2)
        y = max(0, (self.fenetre.winfo_screenheight() - hauteur) // 2 - 12)
        self.fenetre.geometry(f"+{x}+{y}")

    def quitter(self):
        if self._id_anim is not None:
            try:
                self.fenetre.after_cancel(self._id_anim)
            except Exception:
                pass
            self._id_anim = None
        if self.id_after is not None:
            try:
                self.fenetre.after_cancel(self.id_after)
            except Exception:
                pass
            self.id_after = None
        self.fenetre.destroy()

    def lancer_interface(self):
        self.fenetre.mainloop()

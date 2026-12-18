import os
import sys
import json
from tkinter import filedialog, messagebox
import customtkinter
import numpy as np
import sympy as sp
from PIL import Image

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Arc

from Matrice import Matrice


def chemin_ressource(nom_fichier):
    """Retrouve le chemin des fichiers aussi bien dans Spyder que dans un .exe PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nom_fichier)


# ==============================================================================
# CONFIGURATION DU THEME BLANC SUR FOND SOMBRE
# ==============================================================================
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme(chemin_ressource("blanc.json"))

BLANC = "#FFFFFF"
BLANC_HOVER = "#DCDCDC"
FOND_SOMBRE = "#242424"


# ==============================================================================
# COMPOSANT : GRILLE MATRICE 4x4
# ==============================================================================
class GrilleMatrice(customtkinter.CTkFrame):
    def __init__(self, master, titre="Matrice", largeur_case=85):
        super().__init__(master)
        self.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.titre = customtkinter.CTkLabel(self, text=titre, font=("Arial", 14, "bold"))
        self.titre.grid(row=0, column=0, columnspan=4, pady=(5, 10))

        self.cases = []
        for i in range(4):
            ligne_cases = []
            for j in range(4):
                if i < 3 and j < 3:
                    couleur_fond = "#2b2b2b"
                    couleur_texte = "#FFFFFF"
                elif i < 3 and j == 3:
                    couleur_fond = BLANC
                    couleur_texte = "#000000"
                else:
                    couleur_fond = "#1e1e1e"
                    couleur_texte = "#FFFFFF"

                lbl = customtkinter.CTkLabel(
                    self,
                    text="0",
                    width=largeur_case,
                    height=35,
                    fg_color=couleur_fond,
                    text_color=couleur_texte,
                    corner_radius=6,
                    font=("Consolas", 12),
                )
                lbl.grid(row=i + 1, column=j, padx=3, pady=3, sticky="ew")
                ligne_cases.append(lbl)
            self.cases.append(ligne_cases)

    def mettre_a_jour(self, matrice_4x4):
        for i in range(4):
            for j in range(4):
                val = matrice_4x4[i, j]
                if isinstance(val, (float, np.floating)):
                    texte = f"{round(float(val), 3):g}"
                else:
                    texte = str(val)
                self.cases[i][j].configure(text=texte)


# ==============================================================================
# COMPOSANT : TRIEDRE DE REFERENCE NORMALISE (X droite, Z haut, Y fond)
# ==============================================================================
class TriedreReference(customtkinter.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FOND_SOMBRE, corner_radius=0)

        self.titre = customtkinter.CTkLabel(
            self,
            text="Norme prise pour les repères",
            font=("Arial", 15, "bold"),
            text_color=BLANC,
        )
        self.titre.pack(pady=(5, 5))

        self.canvas = customtkinter.CTkCanvas(
            self, width=280, height=190, bg=FOND_SOMBRE, highlightthickness=0
        )
        self.canvas.pack()

        ox, oy = 95, 135

        # Axe Z vers le haut
        self.canvas.create_line(ox, oy, ox, oy - 95, fill=BLANC, width=3, arrow="last")
        self.canvas.create_text(ox, oy - 110, text="Z", fill=BLANC, font=("Arial", 14, "bold"))

        # Axe X vers la droite
        self.canvas.create_line(ox, oy, ox + 115, oy, fill=BLANC, width=3, arrow="last")
        self.canvas.create_text(ox + 132, oy, text="X", fill=BLANC, font=("Arial", 14, "bold"))

        # Axe Y vers le fond : cercle avec croix à l'origine
        r = 12
        self.canvas.create_oval(ox - r, oy - r, ox + r, oy + r, outline=BLANC, fill=FOND_SOMBRE, width=2.5)
        d = int(r * 0.7)
        self.canvas.create_line(ox - d, oy - d, ox + d, oy + d, fill=BLANC, width=2.5)
        self.canvas.create_line(ox - d, oy + d, ox + d, oy - d, fill=BLANC, width=2.5)
        self.canvas.create_text(ox - 24, oy + 20, text="Y", fill=BLANC, font=("Arial", 14, "bold"))


# ==============================================================================
# APPLICATION PRINCIPALE
# ==============================================================================
class App(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.title("Axe Solver")
        self.geometry("1420x740")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.matrices = {}
        self.matrice_active = None
        self.ordre_produit = []

        # ======================================================================
        # 1. MENU LATERAL (Colonne 0)
        # ======================================================================
        self.sidebar = customtkinter.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        self.titre_menu = customtkinter.CTkLabel(
            self.sidebar, text="Axe Solver", font=("Arial", 17, "bold"), text_color=BLANC
        )
        self.titre_menu.grid(row=0, column=0, padx=20, pady=(25, 25))

        self.btn_page_matrice = customtkinter.CTkButton(
            self.sidebar, text="Matrice", command=self.afficher_page_matrice
        )
        self.btn_page_matrice.grid(row=1, column=0, padx=20, pady=8, sticky="ew")

        self.btn_page_produit = customtkinter.CTkButton(
            self.sidebar, text="Calcul matriciel", command=self.afficher_page_produit
        )
        self.btn_page_produit.grid(row=2, column=0, padx=20, pady=8, sticky="ew")

        self.btn_page_rep = customtkinter.CTkButton(
            self.sidebar, text="Représentation", command=self.afficher_page_representation
        )
        self.btn_page_rep.grid(row=3, column=0, padx=20, pady=8, sticky="ew")

        self.btn_page_chg = customtkinter.CTkButton(
            self.sidebar, text="Changement de repère", command=self.afficher_page_changement
        )
        self.btn_page_chg.grid(row=4, column=0, padx=20, pady=8, sticky="ew")

        # Logo blanc en bas du menu
        self.mon_logo = customtkinter.CTkImage(
            light_image=Image.open(chemin_ressource("logo_blanc.png")),
            dark_image=Image.open(chemin_ressource("logo_blanc.png")),
            size=(80, 80),
        )
        self.label_logo = customtkinter.CTkLabel(self.sidebar, image=self.mon_logo, text="")
        self.label_logo.grid(row=6, column=0, padx=20, pady=20, sticky="s")

        # ======================================================================
        # 2. PAGE 1 : MATRICE
        # ======================================================================
        self.page_matrice = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_matrice.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)

        # Barre de sauvegarde / importation en haut à droite
        self.barre_io = customtkinter.CTkFrame(self.page_matrice, fg_color="transparent")
        self.barre_io.grid(row=0, column=0, columnspan=7, padx=15, pady=(15, 0), sticky="ew")

        self.btn_importer = customtkinter.CTkButton(
            self.barre_io,
            text="Importer (.json)",
            width=140,
            fg_color="transparent",
            border_width=1,
            border_color=BLANC,
            text_color=BLANC,
            hover_color="#333333",
            command=self.importer_config,
        )
        self.btn_importer.pack(side="right", padx=(8, 0))

        self.btn_enregistrer = customtkinter.CTkButton(
            self.barre_io,
            text="Enregistrer (.json)",
            width=150,
            fg_color="transparent",
            border_width=1,
            border_color=BLANC,
            text_color=BLANC,
            hover_color="#333333",
            command=self.enregistrer_config,
        )
        self.btn_enregistrer.pack(side="right", padx=8)

        # Barre de création d'une matrice
        self.entry_repere = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Numéro de repère")
        self.entry_repere.grid(row=1, column=0, padx=8, pady=(15, 10), sticky="ew")
        self.entry_repere.bind("<Return>", self.ajouter)

        self.entry_angle = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Angle")
        self.entry_angle.grid(row=1, column=1, padx=8, pady=(15, 10), sticky="ew")
        self.entry_angle.bind("<Return>", self.ajouter)

        self.axe_menu = customtkinter.CTkOptionMenu(
            self.page_matrice,
            values=["x", "y", "z"],
            fg_color=BLANC,
            text_color="#000000",
            button_color=BLANC,
            button_hover_color=BLANC_HOVER,
        )
        self.axe_menu.grid(row=1, column=2, padx=8, pady=(15, 10), sticky="ew")

        self.entry_Tx = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Tx")
        self.entry_Tx.grid(row=1, column=3, padx=8, pady=(15, 10), sticky="ew")
        self.entry_Tx.bind("<Return>", self.ajouter)

        self.entry_Ty = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Ty")
        self.entry_Ty.grid(row=1, column=4, padx=8, pady=(15, 10), sticky="ew")
        self.entry_Ty.bind("<Return>", self.ajouter)

        self.entry_Tz = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Tz")
        self.entry_Tz.grid(row=1, column=5, padx=8, pady=(15, 10), sticky="ew")
        self.entry_Tz.bind("<Return>", self.ajouter)

        self.button = customtkinter.CTkButton(
            self.page_matrice,
            text="Ajouter",
            fg_color=BLANC,
            hover_color=BLANC_HOVER,
            text_color="#000000",
            font=("Arial", 13, "bold"),
            command=self.ajouter,
        )
        self.button.grid(row=1, column=6, padx=8, pady=(15, 10), sticky="ew")

        # Zone centrale : Grille symbolique | Menu + Slider | Grille numérique
        self.zone_bas = customtkinter.CTkFrame(self.page_matrice, fg_color="transparent")
        self.zone_bas.grid(row=2, column=0, columnspan=7, padx=10, pady=15, sticky="nsew")
        self.zone_bas.grid_columnconfigure((0, 1, 2), weight=1)

        self.grille_rep = GrilleMatrice(self.zone_bas, titre="Représentation")
        self.grille_rep.grid(row=0, column=0, padx=5)

        self.frame_milieu = customtkinter.CTkFrame(self.zone_bas, fg_color="transparent")
        self.frame_milieu.grid(row=0, column=1, padx=10)

        self.frame_sel_suppr = customtkinter.CTkFrame(self.frame_milieu, fg_color="transparent")
        self.frame_sel_suppr.pack(pady=(0, 15))

        self.menu_selection = customtkinter.CTkOptionMenu(
            self.frame_sel_suppr,
            values=["Aucune"],
            fg_color=BLANC,
            text_color="#000000",
            button_color=BLANC,
            button_hover_color=BLANC_HOVER,
            command=self.selectionner_matrice,
        )
        self.menu_selection.pack(side="left", padx=(0, 8))

        self.btn_supprimer = customtkinter.CTkButton(
            self.frame_sel_suppr,
            text="✕",
            width=34,
            fg_color=BLANC,
            hover_color=BLANC_HOVER,
            text_color="#000000",
            font=("Arial", 14, "bold"),
            command=self.supprimer_matrice,
        )
        self.btn_supprimer.pack(side="left")

        self.label_repere = customtkinter.CTkLabel(
            self.frame_milieu, text="Repère : -", font=("Arial", 18, "bold"), text_color=BLANC
        )
        self.label_repere.pack(pady=(0, 15))

        self.slider_angle = customtkinter.CTkSlider(
            self.frame_milieu,
            from_=-180,
            to=180,
            width=210,
            progress_color=BLANC,
            button_color=BLANC,
            button_hover_color=BLANC_HOVER,
            command=self.changer_angle,
        )
        self.slider_angle.pack()

        self.grille_num = GrilleMatrice(self.zone_bas, titre="Numérique")
        self.grille_num.grid(row=0, column=2, padx=5)

        # Trièdre de référence en grand sous les matrices
        self.triedre = TriedreReference(self.page_matrice)
        self.triedre.grid(row=3, column=0, columnspan=7, pady=(10, 15))

        # ======================================================================
        # 3. PAGE 2 : CALCUL MATRICIEL (PRODUIT)
        # ======================================================================
        self.page_produit = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_produit.grid_columnconfigure(0, weight=1)

        self.zone_chaine = customtkinter.CTkFrame(
            self.page_produit, border_width=2, border_color=BLANC
        )
        self.zone_chaine.grid(row=0, column=0, padx=20, pady=(15, 8), sticky="ew")

        self.zone_milieu_prod = customtkinter.CTkFrame(self.page_produit, fg_color="transparent")
        self.zone_milieu_prod.grid(row=1, column=0, padx=20, pady=8, sticky="ew")
        self.zone_milieu_prod.grid_columnconfigure((0, 1), weight=1)

        self.grille_prod_rep = GrilleMatrice(
            self.zone_milieu_prod, titre="Représentation Produit", largeur_case=115
        )
        self.grille_prod_rep.grid(row=0, column=0, padx=8)

        self.grille_prod_num = GrilleMatrice(
            self.zone_milieu_prod, titre="Produit Numérique", largeur_case=80
        )
        self.grille_prod_num.grid(row=0, column=1, padx=8)

        self.zone_sliders_prod = customtkinter.CTkFrame(self.page_produit)
        self.zone_sliders_prod.grid(row=2, column=0, padx=20, pady=8, sticky="ew")

        self.zone_reserve = customtkinter.CTkFrame(self.page_produit)
        self.zone_reserve.grid(row=3, column=0, padx=20, pady=(8, 15), sticky="ew")

        # ======================================================================
        # 4. PAGE 3 : REPRESENTATION 2D / 3D
        # ======================================================================
        self.page_rep = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_rep.grid_columnconfigure(0, weight=1)
        self.page_rep.grid_rowconfigure(1, weight=1)

        self.barre_rep_haut = customtkinter.CTkFrame(self.page_rep, fg_color="transparent")
        self.barre_rep_haut.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="ew")

        self.mode_vue = customtkinter.CTkSegmentedButton(
            self.barre_rep_haut,
            values=["2D", "3D"],
            selected_color=BLANC,
            selected_hover_color=BLANC_HOVER,
            text_color="#000000",
            unselected_color="#2b2b2b",
            command=self.changer_mode_vue,
        )
        self.mode_vue.set("2D")
        self.mode_vue.pack(side="left", padx=(0, 15))

        # Contrôles de zoom
        self.zoom_facteur = 1.0
        self.btn_zoom_moins = customtkinter.CTkButton(
            self.barre_rep_haut,
            text="−",
            width=36,
            fg_color=BLANC,
            hover_color=BLANC_HOVER,
            text_color="#000000",
            font=("Arial", 16, "bold"),
            command=lambda: self.ajuster_zoom(1.25),
        )
        self.btn_zoom_moins.pack(side="left", padx=2)

        self.lbl_zoom = customtkinter.CTkLabel(
            self.barre_rep_haut, text="100%", width=55, font=("Arial", 13, "bold"), text_color=BLANC
        )
        self.lbl_zoom.pack(side="left", padx=4)

        self.btn_zoom_plus = customtkinter.CTkButton(
            self.barre_rep_haut,
            text="+",
            width=36,
            fg_color=BLANC,
            hover_color=BLANC_HOVER,
            text_color="#000000",
            font=("Arial", 16, "bold"),
            command=lambda: self.ajuster_zoom(0.8),
        )
        self.btn_zoom_plus.pack(side="left", padx=2)

        self.btn_zoom_reset = customtkinter.CTkButton(
            self.barre_rep_haut,
            text="Reset",
            width=65,
            fg_color="transparent",
            border_width=1,
            border_color=BLANC,
            text_color=BLANC,
            hover_color="#333333",
            command=self.reset_zoom,
        )
        self.btn_zoom_reset.pack(side="left", padx=(6, 15))

        self.lbl_coords_eff = customtkinter.CTkLabel(
            self.barre_rep_haut,
            text="Effecteur (R0) : X = 0.0  |  Y = 0.0  |  Z = 0.0",
            font=("Consolas", 14, "bold"),
            text_color=BLANC,
        )
        self.lbl_coords_eff.pack(side="right")

        self.frame_graph = customtkinter.CTkFrame(self.page_rep, fg_color="#1a1a1a")
        self.frame_graph.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")

        self.fig_rep = Figure(figsize=(7, 4.5), dpi=100, facecolor="#1a1a1a")
        self.ax_rep = self.fig_rep.add_subplot(111)
        self.canvas_rep = FigureCanvasTkAgg(self.fig_rep, master=self.frame_graph)
        self.canvas_rep.get_tk_widget().pack(fill="both", expand=True)
        self.canvas_rep.mpl_connect("scroll_event", self.zoom_molette)

        self.zone_sliders_rep = customtkinter.CTkFrame(self.page_rep)
        self.zone_sliders_rep.grid(row=2, column=0, padx=20, pady=(5, 15), sticky="ew")

        # ======================================================================
        # 5. PAGE 4 : CHANGEMENT DE REPERE (EDUCATIF 2D)
        # ======================================================================
        self.page_chg = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_chg.grid_columnconfigure(0, weight=3)
        self.page_chg.grid_columnconfigure(1, weight=2)
        self.page_chg.grid_rowconfigure(1, weight=1)

        self.barre_chg_haut = customtkinter.CTkFrame(self.page_chg, fg_color="transparent")
        self.barre_chg_haut.grid(row=0, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="ew")

        customtkinter.CTkLabel(
            self.barre_chg_haut, text="Axe de rotation :", font=("Arial", 14, "bold"), text_color=BLANC
        ).pack(side="left", padx=(0, 10))

        self.chg_axe_menu = customtkinter.CTkOptionMenu(
            self.barre_chg_haut,
            values=["x", "y", "z"],
            width=80,
            fg_color=BLANC,
            text_color="#000000",
            button_color=BLANC,
            button_hover_color=BLANC_HOVER,
            command=lambda _: self.actualiser_changement_repere(),
        )
        self.chg_axe_menu.set("z")
        self.chg_axe_menu.pack(side="left", padx=(0, 20))

        self.btn_chg_reset = customtkinter.CTkButton(
            self.barre_chg_haut,
            text="Remettre à zéro",
            width=140,
            fg_color="transparent",
            border_width=1,
            border_color=BLANC,
            text_color=BLANC,
            hover_color="#333333",
            command=self.reset_changement_repere,
        )
        self.btn_chg_reset.pack(side="left")

        # Graphique 2D à gauche
        self.frame_chg_graph = customtkinter.CTkFrame(self.page_chg, fg_color="#1a1a1a")
        self.frame_chg_graph.grid(row=1, column=0, padx=(20, 10), pady=5, sticky="nsew")

        self.fig_chg = Figure(figsize=(5.5, 4.2), dpi=100, facecolor="#1a1a1a")
        self.ax_chg = self.fig_chg.add_subplot(111)
        self.canvas_chg = FigureCanvasTkAgg(self.fig_chg, master=self.frame_chg_graph)
        self.canvas_chg.get_tk_widget().pack(fill="both", expand=True)

        # Matrices centrées à droite
        self.frame_chg_droite = customtkinter.CTkFrame(self.page_chg, fg_color="transparent")
        self.frame_chg_droite.grid(row=1, column=1, padx=(10, 20), pady=5, sticky="nsew")
        self.frame_chg_droite.grid_columnconfigure(0, weight=1)
        self.frame_chg_droite.grid_rowconfigure((0, 1), weight=1)

        self.grille_chg_rep = GrilleMatrice(
            self.frame_chg_droite, titre="Matrice symbolique T(0→1)", largeur_case=78
        )
        self.grille_chg_rep.grid(row=0, column=0, pady=5)

        self.grille_chg_num = GrilleMatrice(
            self.frame_chg_droite, titre="Matrice numérique T(0→1)", largeur_case=72
        )
        self.grille_chg_num.grid(row=1, column=0, pady=5)

        # 4 Sliders en bas
        self.zone_chg_sliders = customtkinter.CTkFrame(self.page_chg)
        self.zone_chg_sliders.grid(row=2, column=0, columnspan=2, padx=20, pady=(5, 15), sticky="ew")
        self.zone_chg_sliders.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.chg_sliders = {}
        self.chg_labels = {}
        params_chg = [
            ("angle", "Angle θ (°)", -180, 180, 0),
            ("tx", "Translation Tx", -100, 100, 0),
            ("ty", "Translation Ty", -100, 100, 0),
            ("tz", "Translation Tz", -100, 100, 0),
        ]
        for col, (cle, titre, vmin, vmax, vinit) in enumerate(params_chg):
            carte = customtkinter.CTkFrame(self.zone_chg_sliders, fg_color="#2b2b2b")
            carte.grid(row=0, column=col, padx=6, pady=8, sticky="ew")

            lbl = customtkinter.CTkLabel(
                carte, text=f"{titre} : {vinit}", font=("Arial", 12, "bold"), text_color=BLANC
            )
            lbl.pack(pady=(6, 2))

            sld = customtkinter.CTkSlider(
                carte,
                from_=vmin,
                to=vmax,
                progress_color=BLANC,
                button_color=BLANC,
                button_hover_color=BLANC_HOVER,
                command=lambda val, c=cle, t=titre: self.on_chg_slider(c, t, val),
            )
            sld.set(vinit)
            sld.pack(fill="x", padx=12, pady=(0, 8))

            self.chg_labels[cle] = lbl
            self.chg_sliders[cle] = sld

        # Démarrage sur la page Matrice
        self.afficher_page_matrice()

    # ==========================================================================
    # NAVIGATION ENTRE LES PAGES
    # ==========================================================================
    def _masquer_toutes_pages(self):
        for page in (self.page_matrice, self.page_produit, self.page_rep, self.page_chg):
            page.grid_forget()

    def _style_boutons_menu(self, bouton_actif):
        for btn in (
            self.btn_page_matrice,
            self.btn_page_produit,
            self.btn_page_rep,
            self.btn_page_chg,
        ):
            if btn is bouton_actif:
                btn.configure(fg_color=BLANC, text_color="#000000", hover_color=BLANC_HOVER, border_width=0)
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=BLANC,
                    hover_color="#333333",
                    border_width=1,
                    border_color="#555555",
                )

    def afficher_page_matrice(self):
        self._masquer_toutes_pages()
        self.page_matrice.grid(row=0, column=1, sticky="nsew")
        self._style_boutons_menu(self.btn_page_matrice)

        if self.matrice_active is not None:
            deg = np.degrees(self.matrice_active.angle)
            self.slider_angle.set(deg)
            self.label_repere.configure(text=f"Repère T{self.matrice_active.numero}  |  {deg:.1f}°")
            self.grille_num.mettre_a_jour(self.matrice_active.mat)

    def afficher_page_produit(self):
        self._masquer_toutes_pages()
        self.page_produit.grid(row=0, column=1, sticky="nsew")
        self._style_boutons_menu(self.btn_page_produit)
        self.actualiser_page_produit()

    def afficher_page_representation(self):
        self._masquer_toutes_pages()
        self.page_rep.grid(row=0, column=1, sticky="nsew")
        self._style_boutons_menu(self.btn_page_rep)
        self.actualiser_page_representation()

    def afficher_page_changement(self):
        self._masquer_toutes_pages()
        self.page_chg.grid(row=0, column=1, sticky="nsew")
        self._style_boutons_menu(self.btn_page_chg)
        self.actualiser_changement_repere()

    # ==========================================================================
    # LOGIQUE PAGE MATRICE
    # ==========================================================================
    def vider_champ_proprement(self, entry, placeholder):
        entry.delete(0, "end")
        entry.configure(placeholder_text=placeholder)

    def ajouter(self, event=None):
        txt_num = self.entry_repere.get().strip()
        if not txt_num:
            return
        try:
            num = int(txt_num)
            ang = float(self.entry_angle.get() or 0)
            axe = self.axe_menu.get()
            tx = float(self.entry_Tx.get() or 0)
            ty = float(self.entry_Ty.get() or 0)
            tz = float(self.entry_Tz.get() or 0)
        except ValueError:
            messagebox.showerror("Saisie invalide", "Veuillez saisir des valeurs numériques valides.")
            return

        M = Matrice(num, ang, axe, tx, ty, tz)
        self.matrices[num] = M
        self.matrice_active = M

        self.slider_angle.set(ang)
        self.label_repere.configure(text=f"Repère T{num}  |  {ang:.1f}°")
        self.grille_rep.mettre_a_jour(M.rep)
        self.grille_num.mettre_a_jour(M.mat)

        liste_noms = [f"T{n}" for n in sorted(self.matrices.keys())]
        self.menu_selection.configure(values=liste_noms)
        self.menu_selection.set(f"T{num}")

        # Retirer le focus et réinitialiser les champs en conservant les placeholders
        self.focus()
        self.vider_champ_proprement(self.entry_repere, "Numéro de repère")
        self.vider_champ_proprement(self.entry_angle, "Angle")
        self.vider_champ_proprement(self.entry_Tx, "Tx")
        self.vider_champ_proprement(self.entry_Ty, "Ty")
        self.vider_champ_proprement(self.entry_Tz, "Tz")

    def selectionner_matrice(self, choix):
        if choix == "Aucune" or not self.matrices:
            return
        num = int(choix[1:])
        if num not in self.matrices:
            return
        M = self.matrices[num]
        self.matrice_active = M

        angle_deg = np.degrees(M.angle)
        self.slider_angle.set(angle_deg)
        self.label_repere.configure(text=f"Repère T{num}  |  {angle_deg:.1f}°")
        self.grille_rep.mettre_a_jour(M.rep)
        self.grille_num.mettre_a_jour(M.mat)

    def supprimer_matrice(self):
        if self.matrice_active is None:
            return
        num = self.matrice_active.numero
        if num in self.matrices:
            del self.matrices[num]
        if num in self.ordre_produit:
            self.ordre_produit.remove(num)

        if self.matrices:
            premier = sorted(self.matrices.keys())[0]
            liste_noms = [f"T{n}" for n in sorted(self.matrices.keys())]
            self.menu_selection.configure(values=liste_noms)
            self.menu_selection.set(f"T{premier}")
            self.selectionner_matrice(f"T{premier}")
        else:
            self.matrice_active = None
            self.menu_selection.configure(values=["Aucune"])
            self.menu_selection.set("Aucune")
            self.label_repere.configure(text="Repère : -")
            self.slider_angle.set(0)
            identite = np.eye(4)
            self.grille_rep.mettre_a_jour(identite)
            self.grille_num.mettre_a_jour(identite)

    def changer_angle(self, valeur):
        if self.matrice_active is not None:
            num = self.matrice_active.numero
            self.label_repere.configure(text=f"Repère T{num}  |  {valeur:.1f}°")
            self.matrice_active.set_angle(valeur)
            self.grille_num.mettre_a_jour(self.matrice_active.mat)

    def enregistrer_config(self):
        if not self.matrices:
            messagebox.showinfo("Information", "Aucune matrice à enregistrer.")
            return
        chemin = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("Fichier JSON", "*.json")],
            title="Enregistrer la configuration du robot",
        )
        if not chemin:
            return

        donnees = {
            "ordre_produit": self.ordre_produit,
            "matrices": [
                {
                    "numero": M.numero,
                    "angle_deg": float(np.degrees(M.angle)),
                    "axe_rot": M.axe_rot,
                    "tx": float(M.tx),
                    "ty": float(M.ty),
                    "tz": float(M.tz),
                }
                for M in self.matrices.values()
            ],
        }
        try:
            with open(chemin, "w", encoding="utf-8") as f:
                json.dump(donnees, f, indent=4)
        except Exception as e:
            messagebox.showerror("Erreur d'enregistrement", f"Impossible de sauvegarder le fichier : {e}")

    def importer_config(self):
        chemin = filedialog.askopenfilename(
            filetypes=[("Fichier JSON", "*.json")],
            title="Importer une configuration de robot",
        )
        if not chemin:
            return
        try:
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)

            self.matrices.clear()
            for item in donnees.get("matrices", []):
                M = Matrice(
                    item["numero"],
                    item["angle_deg"],
                    item["axe_rot"],
                    item["tx"],
                    item["ty"],
                    item["tz"],
                )
                self.matrices[M.numero] = M

            self.ordre_produit = [n for n in donnees.get("ordre_produit", []) if n in self.matrices]

            if self.matrices:
                liste_noms = [f"T{n}" for n in sorted(self.matrices.keys())]
                self.menu_selection.configure(values=liste_noms)
                premier = sorted(self.matrices.keys())[0]
                self.menu_selection.set(f"T{premier}")
                self.selectionner_matrice(f"T{premier}")
        except Exception as e:
            messagebox.showerror("Erreur d'importation", f"Impossible de lire le fichier : {e}")

    # ==========================================================================
    # LOGIQUE PAGE CALCUL MATRICIEL (PRODUIT)
    # ==========================================================================
    def actualiser_page_produit(self):
        # 1. Chaîne du haut
        for w in self.zone_chaine.winfo_children():
            w.destroy()

        if not self.ordre_produit:
            lbl_info = customtkinter.CTkLabel(
                self.zone_chaine,
                text="Cliquez sur les matrices disponibles en bas pour composer le produit (ex : T1 × T2 × T3)",
                text_color="#B3B3B3",
                font=("Arial", 14),
            )
            lbl_info.pack(expand=True, fill="both", pady=18)
        else:
            conteneur_chaine = customtkinter.CTkFrame(self.zone_chaine, fg_color="transparent")
            conteneur_chaine.pack(pady=10, padx=12, anchor="w")
            for idx, num in enumerate(self.ordre_produit):
                if idx > 0:
                    customtkinter.CTkLabel(
                        conteneur_chaine, text="×", font=("Arial", 20, "bold"), text_color=BLANC
                    ).pack(side="left", padx=6)

                btn_bloc = customtkinter.CTkButton(
                    conteneur_chaine,
                    text=f"T{num}  ✕",
                    width=88,
                    height=40,
                    fg_color=BLANC,
                    hover_color=BLANC_HOVER,
                    text_color="#000000",
                    font=("Arial", 14, "bold"),
                    command=lambda n=num: self.retirer_de_chaine(n),
                )
                btn_bloc.pack(side="left", padx=4)

        # 2. Sliders pleine largeur sous les matrices
        for w in self.zone_sliders_prod.winfo_children():
            w.destroy()

        if self.ordre_produit:
            conteneur_sliders = customtkinter.CTkFrame(self.zone_sliders_prod, fg_color="transparent")
            conteneur_sliders.pack(fill="x", expand=True, padx=8, pady=8)

            for col, num in enumerate(self.ordre_produit):
                conteneur_sliders.grid_columnconfigure(col, weight=1)
                M = self.matrices[num]
                deg = np.degrees(M.angle)

                carte = customtkinter.CTkFrame(conteneur_sliders, fg_color="#2b2b2b")
                carte.grid(row=0, column=col, padx=6, sticky="ew")

                lbl_s = customtkinter.CTkLabel(
                    carte,
                    text=f"T{num} ({M.axe_rot}) : {deg:.1f}°",
                    font=("Arial", 13, "bold"),
                    text_color=BLANC,
                )
                lbl_s.pack(pady=(6, 2))

                sld = customtkinter.CTkSlider(
                    carte,
                    from_=-180,
                    to=180,
                    progress_color=BLANC,
                    button_color=BLANC,
                    button_hover_color=BLANC_HOVER,
                    command=lambda val, n=num, l=lbl_s: self.slider_produit_bouge(val, n, l),
                )
                sld.set(deg)
                sld.pack(fill="x", padx=12, pady=(0, 8))

        # 3. Réserve du bas
        for w in self.zone_reserve.winfo_children():
            w.destroy()

        dispos = [n for n in sorted(self.matrices.keys()) if n not in self.ordre_produit]
        if not dispos:
            lbl_vide = customtkinter.CTkLabel(
                self.zone_reserve,
                text="Toutes les matrices créées sont utilisées (ou aucune matrice créée).",
                text_color="#B3B3B3",
            )
            lbl_vide.pack(expand=True, fill="both", pady=16)
        else:
            conteneur_res = customtkinter.CTkFrame(self.zone_reserve, fg_color="transparent")
            conteneur_res.pack(pady=10, padx=12, anchor="w")

            customtkinter.CTkLabel(
                conteneur_res,
                text="Matrices disponibles :",
                font=("Arial", 13, "bold"),
                text_color=BLANC,
            ).pack(side="left", padx=(4, 12))

            for num in dispos:
                axe = self.matrices[num].axe_rot
                btn_add = customtkinter.CTkButton(
                    conteneur_res,
                    text=f"+ T{num} ({axe})",
                    width=95,
                    height=38,
                    fg_color="transparent",
                    border_width=1,
                    border_color=BLANC,
                    text_color=BLANC,
                    hover_color="#333333",
                    font=("Arial", 13, "bold"),
                    command=lambda n=num: self.ajouter_a_chaine(n),
                )
                btn_add.pack(side="left", padx=5)

        self.calculer_produit_total(recalculer_symbolique=True)

    def ajouter_a_chaine(self, num):
        if num not in self.ordre_produit:
            self.ordre_produit.append(num)
            self.actualiser_page_produit()

    def retirer_de_chaine(self, num):
        if num in self.ordre_produit:
            self.ordre_produit.remove(num)
            self.actualiser_page_produit()

    def slider_produit_bouge(self, valeur, num, label_widget):
        M = self.matrices[num]
        M.set_angle(valeur)
        label_widget.configure(text=f"T{num} ({M.axe_rot}) : {valeur:.1f}°")
        self.calculer_produit_total(recalculer_symbolique=False)

    def calculer_produit_total(self, recalculer_symbolique=True):
        if not self.ordre_produit:
            identite = np.eye(4)
            self.grille_prod_rep.mettre_a_jour(identite)
            self.grille_prod_num.mettre_a_jour(identite)
            return

        mat_totale = self.matrices[self.ordre_produit[0]].mat.copy()
        for num in self.ordre_produit[1:]:
            mat_totale = mat_totale @ self.matrices[num].mat
        self.grille_prod_num.mettre_a_jour(mat_totale)

        if recalculer_symbolique:
            rep_totale = self.matrices[self.ordre_produit[0]].rep
            for num in self.ordre_produit[1:]:
                rep_totale = rep_totale * self.matrices[num].rep
            rep_totale = sp.trigsimp(rep_totale)
            self.grille_prod_rep.mettre_a_jour(rep_totale)

    # ==========================================================================
    # LOGIQUE PAGE REPRESENTATION 2D / 3D
    # ==========================================================================
    def actualiser_page_representation(self):
        for w in self.zone_sliders_rep.winfo_children():
            w.destroy()

        if self.ordre_produit:
            conteneur = customtkinter.CTkFrame(self.zone_sliders_rep, fg_color="transparent")
            conteneur.pack(fill="x", expand=True, padx=8, pady=6)

            for col, num in enumerate(self.ordre_produit):
                conteneur.grid_columnconfigure(col, weight=1)
                M = self.matrices[num]
                deg = np.degrees(M.angle)

                carte = customtkinter.CTkFrame(conteneur, fg_color="#2b2b2b")
                carte.grid(row=0, column=col, padx=6, sticky="ew")

                lbl_s = customtkinter.CTkLabel(
                    carte,
                    text=f"T{num} ({M.axe_rot}) : {deg:.1f}°",
                    font=("Arial", 12, "bold"),
                    text_color=BLANC,
                )
                lbl_s.pack(pady=(5, 2))

                sld = customtkinter.CTkSlider(
                    carte,
                    from_=-180,
                    to=180,
                    progress_color=BLANC,
                    button_color=BLANC,
                    button_hover_color=BLANC_HOVER,
                    command=lambda val, n=num, l=lbl_s: self.slider_rep_bouge(val, n, l),
                )
                sld.set(deg)
                sld.pack(fill="x", padx=10, pady=(0, 6))

        self.dessiner_robot()

    def slider_rep_bouge(self, valeur, num, label_widget):
        M = self.matrices[num]
        M.set_angle(valeur)
        label_widget.configure(text=f"T{num} ({M.axe_rot}) : {valeur:.1f}°")
        self.dessiner_robot()

    def changer_mode_vue(self, valeur):
        self.fig_rep.clear()
        if valeur == "3D":
            self.ax_rep = self.fig_rep.add_subplot(111, projection="3d")
        else:
            self.ax_rep = self.fig_rep.add_subplot(111)
        self.dessiner_robot()

    def ajuster_zoom(self, facteur):
        self.zoom_facteur = np.clip(self.zoom_facteur * facteur, 0.15, 5.0)
        pct = int(round((1.0 / self.zoom_facteur) * 100))
        self.lbl_zoom.configure(text=f"{pct}%")
        self.dessiner_robot()

    def reset_zoom(self):
        self.zoom_facteur = 1.0
        self.lbl_zoom.configure(text="100%")
        self.dessiner_robot()

    def zoom_molette(self, event):
        if event.button == "up":
            self.ajuster_zoom(0.85)
        elif event.button == "down":
            self.ajuster_zoom(1.18)

    def dessiner_robot(self):
        mode = self.mode_vue.get()

        # Sauvegarder l'orientation caméra 3D si active
        elev, azim = 25, -55
        if mode == "3D" and hasattr(self.ax_rep, "elev"):
            elev, azim = self.ax_rep.elev, self.ax_rep.azim

        self.ax_rep.clear()
        self.ax_rep.set_facecolor("#1a1a1a")

        # Calcul des repères cumulés dans R0
        reperes_R0 = [np.eye(4)]
        T_cumul = np.eye(4)
        portee_max = 20.0

        for num in self.ordre_produit:
            M = self.matrices[num]
            portee_max += np.linalg.norm([M.tx, M.ty, M.tz])
            T_cumul = T_cumul @ M.mat
            reperes_R0.append(T_cumul.copy())

        # Coordonnées réelles de l'effecteur dans R0
        eff = reperes_R0[-1][:3, 3]
        self.lbl_coords_eff.configure(
            text=f"Effecteur (R0) : X = {eff[0]:.2f}  |  Y = {eff[1]:.2f}  |  Z = {eff[2]:.2f}"
        )

        lim = portee_max * 1.15 * self.zoom_facteur
        taille_axe = portee_max * 0.14

        if mode == "3D":
            self.ax_rep.view_init(elev=elev, azim=azim)
            self.ax_rep.set_xlim(-lim, lim)
            self.ax_rep.set_ylim(-lim, lim)
            self.ax_rep.set_zlim(-lim * 0.3, lim * 1.3)
            self.ax_rep.set_xlabel("X", color=BLANC)
            self.ax_rep.set_ylabel("Y", color=BLANC)
            self.ax_rep.set_zlabel("Z", color=BLANC)
            self.ax_rep.tick_params(colors="#B3B3B3", labelsize=8)

            pts = np.array([T[:3, 3] for T in reperes_R0])
            self.ax_rep.plot(pts[:, 0], pts[:, 1], pts[:, 2], color=BLANC, linewidth=4, marker="o", markersize=7)

            couleurs_axes = ["#e74c3c", "#2ecc71", "#3498db"]
            noms_axes = ["x", "y", "z"]
            for idx, T in enumerate(reperes_R0):
                orig = T[:3, 3]
                nom_rep = "R0" if idx == 0 else f"R{self.ordre_produit[idx - 1]}"
                self.ax_rep.text(orig[0], orig[1], orig[2] - taille_axe * 0.4, nom_rep, color=BLANC, fontsize=9, fontweight="bold")
                for a in range(3):
                    vec = T[:3, a] * taille_axe
                    self.ax_rep.quiver(
                        orig[0], orig[1], orig[2], vec[0], vec[1], vec[2],
                        color=couleurs_axes[a], linewidth=1.8, arrow_length_ratio=0.25
                    )
                    self.ax_rep.text(
                        orig[0] + vec[0] * 1.15, orig[1] + vec[1] * 1.15, orig[2] + vec[2] * 1.15,
                        f"{noms_axes[a]}{idx}", color=couleurs_axes[a], fontsize=8
                    )
        else:
            # Vue 2D : Schéma cinématique dans le plan XZ relatif à R1 (indépendant de θ1)
            reperes_2D = [np.eye(4)]
            if len(reperes_R0) > 1:
                T1_inv = np.linalg.inv(reperes_R0[1])
                reperes_2D.append(np.eye(4))
                for T in reperes_R0[2:]:
                    reperes_2D.append(T1_inv @ T)

            self.ax_rep.set_xlim(-lim, lim)
            self.ax_rep.set_ylim(-lim * 0.4, lim * 1.4)
            self.ax_rep.set_aspect("equal", adjustable="box")
            self.ax_rep.grid(True, color="#333333", linestyle="--", linewidth=0.6)
            self.ax_rep.set_xlabel("Plan X (dans R1)", color=BLANC, fontsize=10)
            self.ax_rep.set_ylabel("Plan Z (dans R1)", color=BLANC, fontsize=10)
            self.ax_rep.tick_params(colors="#B3B3B3", labelsize=8)

            pts_x = [T[0, 3] for T in reperes_2D]
            pts_z = [T[2, 3] for T in reperes_2D]
            self.ax_rep.plot(pts_x, pts_z, color=BLANC, linewidth=4, marker="o", markersize=8, zorder=3)

            for idx, T in enumerate(reperes_2D):
                ox, oz = T[0, 3], T[2, 3]
                nom_rep = "O0" if idx == 0 else f"O{self.ordre_produit[idx - 1]}"
                self.ax_rep.text(
                    ox, oz - taille_axe * 0.55, nom_rep, color=BLANC, fontsize=9,
                    fontweight="bold", ha="center",
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="#1a1a1a", edgecolor="none", alpha=0.8),
                )

                # Axe local X (rouge) et Z (bleu)
                vx = T[:3, 0] * taille_axe
                vz = T[:3, 2] * taille_axe
                self.ax_rep.annotate(
                    "", xy=(ox + vx[0], oz + vx[2]), xytext=(ox, oz),
                    arrowprops=dict(arrowstyle="->", color="#e74c3c", lw=2)
                )
                self.ax_rep.text(
                    ox + vx[0] * 1.18, oz + vx[2] * 1.18, f"x{idx}", color="#e74c3c",
                    fontsize=8, fontweight="bold", ha="center", va="center"
                )

                self.ax_rep.annotate(
                    "", xy=(ox + vz[0], oz + vz[2]), xytext=(ox, oz),
                    arrowprops=dict(arrowstyle="->", color="#3498db", lw=2)
                )
                self.ax_rep.text(
                    ox + vz[0] * 1.18, oz + vz[2] * 1.18, f"z{idx}", color="#3498db",
                    fontsize=8, fontweight="bold", ha="center", va="center"
                )

                # Arc d'angle pour les articulations > 1
                if idx >= 2:
                    num_m = self.ordre_produit[idx - 1]
                    ang_deg = np.degrees(self.matrices[num_m].angle)
                    if abs(ang_deg) > 1.0:
                        t1, t2 = (0, ang_deg) if ang_deg >= 0 else (ang_deg, 0)
                        arc = Arc(
                            (ox, oz), taille_axe * 1.1, taille_axe * 1.1,
                            angle=0, theta1=t1, theta2=t2, color="#f39c12", lw=1.8
                        )
                        self.ax_rep.add_patch(arc)
                        rad_mid = np.radians(ang_deg / 2.0)
                        self.ax_rep.text(
                            ox + np.cos(rad_mid) * taille_axe * 0.75,
                            oz + np.sin(rad_mid) * taille_axe * 0.75,
                            f"θ{num_m}={ang_deg:.0f}°", color="#f39c12", fontsize=8, fontweight="bold"
                        )

        self.canvas_rep.draw()

    # ==========================================================================
    # LOGIQUE PAGE CHANGEMENT DE REPERE (EDUCATIF 2D)
    # ==========================================================================
    def on_chg_slider(self, cle, titre, valeur):
        unite = "°" if cle == "angle" else ""
        self.chg_labels[cle].configure(text=f"{titre} : {valeur:.1f}{unite}")
        self.actualiser_changement_repere()

    def reset_changement_repere(self):
        defaults = [("angle", "Angle θ (°)", 0), ("tx", "Translation Tx", 0), ("ty", "Translation Ty", 0), ("tz", "Translation Tz", 0)]
        for cle, titre, val in defaults:
            self.chg_sliders[cle].set(val)
            self.chg_labels[cle].configure(text=f"{titre} : {val}")
        self.actualiser_changement_repere()

    def actualiser_changement_repere(self):
        axe = self.chg_axe_menu.get()
        ang = self.chg_sliders["angle"].get()
        tx = self.chg_sliders["tx"].get()
        ty = self.chg_sliders["ty"].get()
        tz = self.chg_sliders["tz"].get()

        M_chg = Matrice(1, ang, axe, tx, ty, tz)
        self.grille_chg_rep.mettre_a_jour(M_chg.rep)
        self.grille_chg_num.mettre_a_jour(M_chg.mat)

        # Sélection automatique du plan 2D perpendiculaire à l'axe de rotation
        if axe == "x":
            i_h, i_v, nom_h, nom_v = 1, 2, "Y", "Z"
        elif axe == "y":
            i_h, i_v, nom_h, nom_v = 0, 2, "X", "Z"
        else:
            i_h, i_v, nom_h, nom_v = 0, 1, "X", "Y"

        self.ax_chg.clear()
        self.ax_chg.set_facecolor("#1a1a1a")

        lim = 140.0
        taille_axe = 45.0
        self.ax_chg.set_xlim(-lim, lim)
        self.ax_chg.set_ylim(-lim, lim)
        self.ax_chg.set_aspect("equal", adjustable="box")
        self.ax_chg.grid(True, color="#333333", linestyle="--", linewidth=0.6)
        self.ax_chg.set_xlabel(f"Axe {nom_h}0 (Rotation autour de {axe.upper()})", color=BLANC, fontsize=10)
        self.ax_chg.set_ylabel(f"Axe {nom_v}0", color=BLANC, fontsize=10)
        self.ax_chg.tick_params(colors="#B3B3B3", labelsize=8)

        # Repère de base R0 (pointillés)
        self.ax_chg.annotate("", xy=(taille_axe, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#888888", lw=2, ls="--"))
        self.ax_chg.text(taille_axe + 6, 0, f"{nom_h}0", color="#B3B3B3", fontsize=10, fontweight="bold")
        self.ax_chg.annotate("", xy=(0, taille_axe), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#888888", lw=2, ls="--"))
        self.ax_chg.text(0, taille_axe + 6, f"{nom_v}0", color="#B3B3B3", fontsize=10, fontweight="bold")
        self.ax_chg.text(-14, -14, "O0", color="#B3B3B3", fontsize=10, fontweight="bold")

        # Vecteur translation O0 -> O1 en blanc
        o1_h = M_chg.mat[i_h, 3]
        o1_v = M_chg.mat[i_v, 3]
        if np.hypot(o1_h, o1_v) > 1.0:
            self.ax_chg.annotate("", xy=(o1_h, o1_v), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color=BLANC, lw=2, ls=":"))

        # Repère mobile R1 (traits pleins colorés)
        uh_h, uh_v = M_chg.mat[i_h, i_h] * taille_axe, M_chg.mat[i_v, i_h] * taille_axe
        uv_h, uv_v = M_chg.mat[i_h, i_v] * taille_axe, M_chg.mat[i_v, i_v] * taille_axe

        self.ax_chg.annotate("", xy=(o1_h + uh_h, o1_v + uh_v), xytext=(o1_h, o1_v), arrowprops=dict(arrowstyle="->", color="#e74c3c", lw=2.8))
        self.ax_chg.text(o1_h + uh_h * 1.18, o1_v + uh_v * 1.18, f"{nom_h}1", color="#e74c3c", fontsize=11, fontweight="bold")

        self.ax_chg.annotate("", xy=(o1_h + uv_h, o1_v + uv_v), xytext=(o1_h, o1_v), arrowprops=dict(arrowstyle="->", color="#3498db", lw=2.8))
        self.ax_chg.text(o1_h + uv_h * 1.18, o1_v + uv_v * 1.18, f"{nom_v}1", color="#3498db", fontsize=11, fontweight="bold")

        self.ax_chg.plot([o1_h], [o1_v], marker="o", color=BLANC, markersize=7)
        self.ax_chg.text(o1_h - 14, o1_v - 16, "O1", color=BLANC, fontsize=10, fontweight="bold")

        # Arc d'angle autour de O1
        if abs(ang) > 1.0:
            t1, t2 = (0, ang) if ang >= 0 else (ang, 0)
            arc = Arc((o1_h, o1_v), taille_axe * 1.1, taille_axe * 1.1, angle=0, theta1=t1, theta2=t2, color="#f39c12", lw=2)
            self.ax_chg.add_patch(arc)
            self.ax_chg.text(o1_h + 15, o1_v + 15, f"θ = {ang:.1f}°", color="#f39c12", fontsize=10, fontweight="bold")

        self.canvas_chg.draw()


if __name__ == "__main__":
    app = App()
    app.mainloop()

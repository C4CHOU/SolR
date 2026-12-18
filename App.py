import customtkinter
import numpy as np
import sympy as sp
import json
from tkinter import filedialog, messagebox
from PIL import Image
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Arc
from Matrice import Matrice

customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("orange.json")

ORANGE = "#FB4C0D"
ORANGE_HOVER = "#C93B08"
BG_FOND = "#242424"


class TriedreReference(customtkinter.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")

        titre = customtkinter.CTkLabel(
            self,
            text="Norme prise pour les repères",
            font=("Arial", 16, "bold"),
            text_color="gray85"
        )
        titre.pack(pady=(5, 0))

        canvas = customtkinter.CTkCanvas(
            self, width=320, height=250, bg=BG_FOND, highlightthickness=0
        )
        canvas.pack(padx=10, pady=(0, 5))

        # Origine O du trièdre
        ox, oy = 110, 185

        # Axe Z vers le haut (vertical, orange)
        canvas.create_line(ox, oy, ox, oy - 135, fill=ORANGE, width=3.5, arrow="last", arrowshape=(12, 15, 5))
        canvas.create_text(ox, oy - 152, text="Z", fill=ORANGE, font=("Arial", 15, "bold"))

        # Axe X vers la droite (horizontal, orange)
        canvas.create_line(ox, oy, ox + 135, oy, fill=ORANGE, width=3.5, arrow="last", arrowshape=(12, 15, 5))
        canvas.create_text(ox + 152, oy, text="X", fill=ORANGE, font=("Arial", 15, "bold"))

        # Axe Y vers le fond : rond avec une croix à l'origine (tout en orange)
        r = 12
        canvas.create_oval(ox - r, oy - r, ox + r, oy + r, fill=BG_FOND, outline=ORANGE, width=3)
        d = 8
        canvas.create_line(ox - d, oy - d, ox + d, oy + d, fill=ORANGE, width=2.5)
        canvas.create_line(ox - d, oy + d, ox + d, oy - d, fill=ORANGE, width=2.5)
        canvas.create_text(ox - 24, oy + 20, text="Y", fill=ORANGE, font=("Arial", 15, "bold"))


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
                    couleur = "#2b2b2b"
                elif i < 3 and j == 3:
                    couleur = ORANGE
                else:
                    couleur = "#1e1e1e"

                lbl = customtkinter.CTkLabel(
                    self, text="0", width=largeur_case, height=35,
                    fg_color=couleur, corner_radius=6, font=("Consolas", 12)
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


class App(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.title("Simulateur Robot 4 Axes")
        self.geometry("1400x760")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.matrices = {}
        self.matrice_active = None
        self.ordre_produit = []

        # Variables pour la page Représentation
        self.mode_vue_rep = "2D"
        self.zoom_rep = 1.0

        # ==========================================
        # 1. MENU LATÉRAL À GAUCHE (Colonne 0)
        # ==========================================
        self.sidebar = customtkinter.CTkFrame(self, width=190, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        self.titre_menu = customtkinter.CTkLabel(
            self.sidebar, text="ROBOT", font=("Arial", 16, "bold")
        )
        self.titre_menu.grid(row=0, column=0, padx=20, pady=(25, 20))

        self.btn_page_matrice = customtkinter.CTkButton(
            self.sidebar, text="Matrice", command=self.afficher_page_matrice
        )
        self.btn_page_matrice.grid(row=1, column=0, padx=20, pady=8, sticky="ew")

        self.btn_page_produit = customtkinter.CTkButton(
            self.sidebar, text="Calcul matriciel", command=self.afficher_page_produit
        )
        self.btn_page_produit.grid(row=2, column=0, padx=20, pady=8, sticky="ew")

        self.btn_page_rep = customtkinter.CTkButton(
            self.sidebar, text="Représentation", command=self.afficher_page_rep
        )
        self.btn_page_rep.grid(row=3, column=0, padx=20, pady=8, sticky="ew")

        self.btn_page_chg = customtkinter.CTkButton(
            self.sidebar, text="Changement de repère", command=self.afficher_page_chg
        )
        self.btn_page_chg.grid(row=4, column=0, padx=20, pady=8, sticky="ew")

        try:
            self.mon_logo = customtkinter.CTkImage(
                light_image=Image.open("logo.png"),
                dark_image=Image.open("logo.png"),
                size=(60, 75)
            )
            self.label_logo = customtkinter.CTkLabel(self.sidebar, image=self.mon_logo, text="")
            self.label_logo.grid(row=6, column=0, padx=20, pady=20, sticky="s")
        except Exception:
            pass

        # ==========================================
        # 2. PAGE "MATRICE"
        # ==========================================
        self.page_matrice = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_matrice.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        self.page_matrice.grid_rowconfigure(3, weight=1)

        # Barre d'enregistrement / importation en haut à droite
        self.barre_fichier = customtkinter.CTkFrame(self.page_matrice, fg_color="transparent")
        self.barre_fichier.grid(row=0, column=0, columnspan=7, padx=10, pady=(15, 0), sticky="e")

        self.btn_enregistrer = customtkinter.CTkButton(
            self.barre_fichier, text="Enregistrer (.json)", width=150,
            fg_color="transparent", border_width=1, command=self.enregistrer_config
        )
        self.btn_enregistrer.pack(side="left", padx=5)

        self.btn_importer = customtkinter.CTkButton(
            self.barre_fichier, text="Importer (.json)", width=150,
            fg_color="transparent", border_width=1, command=self.importer_config
        )
        self.btn_importer.pack(side="left", padx=5)

        # Ligne 1 : Champs de création d'une matrice
        self.entry_repere = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Numéro de repère")
        self.entry_repere.grid(row=1, column=0, padx=10, pady=(15, 10), sticky="ew")

        self.entry_angle = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Angle")
        self.entry_angle.grid(row=1, column=1, padx=10, pady=(15, 10), sticky="ew")

        self.axe_menu = customtkinter.CTkOptionMenu(self.page_matrice, values=["x", "y", "z"])
        self.axe_menu.grid(row=1, column=2, padx=10, pady=(15, 10), sticky="ew")

        self.entry_Tx = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Tx")
        self.entry_Tx.grid(row=1, column=3, padx=10, pady=(15, 10), sticky="ew")

        self.entry_Ty = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Ty")
        self.entry_Ty.grid(row=1, column=4, padx=10, pady=(15, 10), sticky="ew")

        self.entry_Tz = customtkinter.CTkEntry(self.page_matrice, placeholder_text="Tz")
        self.entry_Tz.grid(row=1, column=5, padx=10, pady=(15, 10), sticky="ew")

        for champ in (self.entry_repere, self.entry_angle, self.entry_Tx, self.entry_Ty, self.entry_Tz):
            champ.bind("<Return>", self.ajouter)

        self.button = customtkinter.CTkButton(self.page_matrice, text="Ajouter", command=self.ajouter)
        self.button.grid(row=1, column=6, padx=10, pady=(15, 10), sticky="ew")

        # Ligne 2 : Les 2 grilles + contrôles au centre
        self.zone_bas = customtkinter.CTkFrame(self.page_matrice, fg_color="transparent")
        self.zone_bas.grid(row=2, column=0, columnspan=7, padx=10, pady=(15, 5), sticky="ew")
        self.zone_bas.grid_columnconfigure((0, 1, 2), weight=1)

        self.grille_rep = GrilleMatrice(self.zone_bas, titre="Représentation")
        self.grille_rep.grid(row=0, column=0, padx=5)

        self.frame_milieu = customtkinter.CTkFrame(self.zone_bas, fg_color="transparent")
        self.frame_milieu.grid(row=0, column=1, padx=10)

        self.frame_sel_suppr = customtkinter.CTkFrame(self.frame_milieu, fg_color="transparent")
        self.frame_sel_suppr.pack(pady=(0, 15))

        self.menu_selection = customtkinter.CTkOptionMenu(
            self.frame_sel_suppr, values=["Aucune"], width=150, command=self.selectionner_matrice
        )
        self.menu_selection.pack(side="left", padx=(0, 8))

        self.btn_supprimer = customtkinter.CTkButton(
            self.frame_sel_suppr, text="✕", width=36,
            fg_color=ORANGE, hover_color=ORANGE_HOVER, text_color="white",
            font=("Arial", 14, "bold"), command=self.supprimer_matrice
        )
        self.btn_supprimer.pack(side="left")

        self.label_repere = customtkinter.CTkLabel(
            self.frame_milieu, text="Repère : -", font=("Arial", 18, "bold")
        )
        self.label_repere.pack(pady=(0, 15))

        self.slider_angle = customtkinter.CTkSlider(
            self.frame_milieu, from_=-180, to=180, width=220, command=self.changer_angle
        )
        self.slider_angle.pack()

        self.grille_num = GrilleMatrice(self.zone_bas, titre="Numérique")
        self.grille_num.grid(row=0, column=2, padx=5)

        # Ligne 3 : Grand trièdre de référence en dessous des matrices, fondu dans le décor
        self.triedre = TriedreReference(self.page_matrice)
        self.triedre.grid(row=3, column=0, columnspan=7, pady=(15, 10))

        # ==========================================
        # 3. PAGE "CALCUL MATRICIEL" (PRODUIT)
        # ==========================================
        self.page_produit = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_produit.grid_columnconfigure(0, weight=1)

        self.zone_chaine = customtkinter.CTkFrame(
            self.page_produit, border_width=2, border_color=ORANGE
        )
        self.zone_chaine.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")

        self.zone_milieu_prod = customtkinter.CTkFrame(self.page_produit, fg_color="transparent")
        self.zone_milieu_prod.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.zone_milieu_prod.grid_columnconfigure((0, 1), weight=1)

        self.grille_prod_rep = GrilleMatrice(
            self.zone_milieu_prod, titre="Représentation Produit", largeur_case=125
        )
        self.grille_prod_rep.grid(row=0, column=0, padx=10)

        self.grille_prod_num = GrilleMatrice(
            self.zone_milieu_prod, titre="Produit Numérique", largeur_case=85
        )
        self.grille_prod_num.grid(row=0, column=1, padx=10)

        self.zone_sliders_prod = customtkinter.CTkFrame(self.page_produit)
        self.zone_sliders_prod.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.zone_reserve = customtkinter.CTkFrame(self.page_produit)
        self.zone_reserve.grid(row=3, column=0, padx=20, pady=(10, 20), sticky="ew")

        # ==========================================
        # 4. PAGE "REPRÉSENTATION" (2D XZ + 3D + ZOOM)
        # ==========================================
        self.page_rep = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_rep.grid_columnconfigure(0, weight=1)
        self.page_rep.grid_rowconfigure(1, weight=1)

        self.barre_outils_rep = customtkinter.CTkFrame(self.page_rep)
        self.barre_outils_rep.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="ew")

        self.seg_mode_vue = customtkinter.CTkSegmentedButton(
            self.barre_outils_rep, values=["2D", "3D"], command=self.changer_mode_vue_rep
        )
        self.seg_mode_vue.set("2D")
        self.seg_mode_vue.pack(side="left", padx=15, pady=8)

        self.lbl_info_vue = customtkinter.CTkLabel(
            self.barre_outils_rep,
            text="Plan XZ dans le repère de R1 (indépendant de θ1)",
            text_color=ORANGE, font=("Arial", 13, "bold")
        )
        self.lbl_info_vue.pack(side="left", padx=10)

        # Contrôles de zoom à droite
        self.btn_reset_zoom = customtkinter.CTkButton(
            self.barre_outils_rep, text="Reset", width=65,
            fg_color="transparent", border_width=1, command=self.reset_zoom_rep
        )
        self.btn_reset_zoom.pack(side="right", padx=(5, 15))

        self.btn_zoom_plus = customtkinter.CTkButton(
            self.barre_outils_rep, text="+", width=35, command=lambda: self.appliquer_zoom_rep(1.25)
        )
        self.btn_zoom_plus.pack(side="right", padx=3)

        self.lbl_zoom = customtkinter.CTkLabel(self.barre_outils_rep, text="100%", width=50)
        self.lbl_zoom.pack(side="right", padx=3)

        self.btn_zoom_moins = customtkinter.CTkButton(
            self.barre_outils_rep, text="−", width=35, command=lambda: self.appliquer_zoom_rep(0.8)
        )
        self.btn_zoom_moins.pack(side="right", padx=3)

        # Zone graphique Matplotlib
        self.frame_graph_rep = customtkinter.CTkFrame(self.page_rep)
        self.frame_graph_rep.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")

        self.fig_rep = Figure(figsize=(8, 4.5), dpi=100, facecolor="#1e1e1e")
        self.canvas_rep = FigureCanvasTkAgg(self.fig_rep, master=self.frame_graph_rep)
        self.canvas_rep.get_tk_widget().pack(fill="both", expand=True)
        self.canvas_rep.mpl_connect("scroll_event", self.on_scroll_zoom_rep)

        self.zone_sliders_rep = customtkinter.CTkFrame(self.page_rep)
        self.zone_sliders_rep.grid(row=2, column=0, padx=20, pady=(5, 15), sticky="ew")

        # ==========================================
        # 5. PAGE "CHANGEMENT DE REPÈRE" (2D PÉDAGOGIQUE)
        # ==========================================
        self.page_chg = customtkinter.CTkFrame(self, fg_color="transparent")
        self.page_chg.grid_columnconfigure(0, weight=3)
        self.page_chg.grid_columnconfigure(1, weight=2)
        self.page_chg.grid_rowconfigure(1, weight=1)

        # Barre supérieure
        self.barre_chg = customtkinter.CTkFrame(self.page_chg)
        self.barre_chg.grid(row=0, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="ew")

        customtkinter.CTkLabel(
            self.barre_chg, text="Changement de repère 2D (R0 → R1)  |  Axe de rotation :",
            font=("Arial", 14, "bold")
        ).pack(side="left", padx=(15, 10), pady=8)

        self.seg_axe_chg = customtkinter.CTkSegmentedButton(
            self.barre_chg, values=["x", "y", "z"], command=lambda _: self.maj_changement_repere()
        )
        self.seg_axe_chg.set("z")
        self.seg_axe_chg.pack(side="left", padx=5)

        self.btn_reset_chg = customtkinter.CTkButton(
            self.barre_chg, text="Réinitialiser (0)", width=130,
            fg_color="transparent", border_width=1, command=self.reset_changement_repere
        )
        self.btn_reset_chg.pack(side="left", padx=15)

        self.lbl_plan_chg = customtkinter.CTkLabel(
            self.barre_chg, text="Plan observé : XY (perpendiculaire à Z)",
            text_color=ORANGE, font=("Arial", 13, "bold")
        )
        self.lbl_plan_chg.pack(side="left", padx=10)

        # Graphique 2D à gauche
        self.frame_graph_chg = customtkinter.CTkFrame(self.page_chg)
        self.frame_graph_chg.grid(row=1, column=0, padx=(20, 10), pady=5, sticky="nsew")

        self.fig_chg = Figure(figsize=(5.5, 4.2), dpi=100, facecolor="#1e1e1e")
        self.canvas_chg = FigureCanvasTkAgg(self.fig_chg, master=self.frame_graph_chg)
        self.canvas_chg.get_tk_widget().pack(fill="both", expand=True)

        # Matrices centrées à droite
        self.frame_droite_chg = customtkinter.CTkFrame(self.page_chg, fg_color="transparent")
        self.frame_droite_chg.grid(row=1, column=1, padx=(10, 20), pady=5, sticky="nsew")
        self.frame_droite_chg.grid_columnconfigure(0, weight=1)
        self.frame_droite_chg.grid_rowconfigure((0, 1), weight=1)

        self.grille_chg_rep = GrilleMatrice(
            self.frame_droite_chg, titre="Matrice Symbolique T(0→1)", largeur_case=95
        )
        self.grille_chg_rep.grid(row=0, column=0, pady=5)

        self.grille_chg_num = GrilleMatrice(
            self.frame_droite_chg, titre="Matrice Numérique T(0→1)", largeur_case=70
        )
        self.grille_chg_num.grid(row=1, column=0, pady=5)

        # 4 sliders en bas
        self.zone_sliders_chg = customtkinter.CTkFrame(self.page_chg)
        self.zone_sliders_chg.grid(row=2, column=0, columnspan=2, padx=20, pady=(5, 15), sticky="ew")
        self.zone_sliders_chg.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.sliders_chg = {}
        self.labels_chg = {}
        configs_sliders = [
            ("angle", "Angle θ (°)", -180, 180, 0),
            ("tx", "Translation Tx", -60, 60, 0),
            ("ty", "Translation Ty", -60, 60, 0),
            ("tz", "Translation Tz", -60, 60, 0),
        ]
        for idx, (cle, titre_s, vmin, vmax, vdef) in enumerate(configs_sliders):
            carte = customtkinter.CTkFrame(self.zone_sliders_chg, fg_color="#2b2b2b", corner_radius=8)
            carte.grid(row=0, column=idx, padx=8, pady=8, sticky="ew")

            lbl = customtkinter.CTkLabel(carte, text=f"{titre_s} : {vdef:.1f}", font=("Arial", 12, "bold"))
            lbl.pack(pady=(6, 2))
            self.labels_chg[cle] = lbl

            sld = customtkinter.CTkSlider(
                carte, from_=vmin, to=vmax,
                command=lambda val, c=cle, t=titre_s: self.slider_chg_bouge(val, c, t)
            )
            sld.set(vdef)
            sld.pack(fill="x", padx=12, pady=(2, 8))
            self.sliders_chg[cle] = sld

        # Page initiale
        self.afficher_page_matrice()

    # ==========================================
    # NAVIGATION ENTRE LES PAGES
    # ==========================================
    def _cacher_toutes_pages(self):
        self.page_matrice.grid_forget()
        self.page_produit.grid_forget()
        self.page_rep.grid_forget()
        self.page_chg.grid_forget()
        for btn in (self.btn_page_matrice, self.btn_page_produit, self.btn_page_rep, self.btn_page_chg):
            btn.configure(fg_color="transparent", border_width=1)

    def afficher_page_matrice(self):
        self._cacher_toutes_pages()
        self.page_matrice.grid(row=0, column=1, sticky="nsew")
        self.btn_page_matrice.configure(fg_color=ORANGE, border_width=0)

        if self.matrice_active is not None:
            deg = np.degrees(self.matrice_active.angle)
            self.slider_angle.set(deg)
            self.label_repere.configure(text=f"Repère T{self.matrice_active.numero}  |  {deg:.1f}°")
            self.grille_num.mettre_a_jour(self.matrice_active.mat)

    def afficher_page_produit(self):
        self._cacher_toutes_pages()
        self.page_produit.grid(row=0, column=1, sticky="nsew")
        self.btn_page_produit.configure(fg_color=ORANGE, border_width=0)
        self.actualiser_page_produit()

    def afficher_page_rep(self):
        self._cacher_toutes_pages()
        self.page_rep.grid(row=0, column=1, sticky="nsew")
        self.btn_page_rep.configure(fg_color=ORANGE, border_width=0)
        self.actualiser_page_rep()

    def afficher_page_chg(self):
        self._cacher_toutes_pages()
        self.page_chg.grid(row=0, column=1, sticky="nsew")
        self.btn_page_chg.configure(fg_color=ORANGE, border_width=0)
        self.maj_changement_repere()

    # ==========================================
    # SAUVEGARDE & IMPORTATION JSON
    # ==========================================
    def enregistrer_config(self):
        if not self.matrices:
            messagebox.showwarning("Aucune donnée", "Créez d'abord au moins une matrice avant d'enregistrer.")
            return

        chemin = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("Fichiers JSON", "*.json")],
            title="Enregistrer la configuration du robot"
        )
        if not chemin:
            return

        donnees = {
            "ordre_produit": self.ordre_produit,
            "matrices": [
                {
                    "numero": m.numero,
                    "angle_deg": float(np.degrees(m.angle)),
                    "axe": m.axe_rot,
                    "tx": float(m.tx),
                    "ty": float(m.ty),
                    "tz": float(m.tz)
                }
                for m in self.matrices.values()
            ]
        }
        try:
            with open(chemin, "w", encoding="utf-8") as f:
                json.dump(donnees, f, indent=4)
            messagebox.showinfo("Succès", "Configuration enregistrée avec succès.")
        except Exception as e:
            messagebox.showerror("Erreur d'enregistrement", f"Impossible de sauvegarder le fichier :\n{e}")

    def importer_config(self):
        chemin = filedialog.askopenfilename(
            filetypes=[("Fichiers JSON", "*.json")],
            title="Importer une configuration de robot"
        )
        if not chemin:
            return

        try:
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)

            self.matrices.clear()
            for item in donnees.get("matrices", []):
                num = int(item["numero"])
                M = Matrice(
                    num,
                    float(item.get("angle_deg", 0)),
                    item.get("axe", "z"),
                    float(item.get("tx", 0)),
                    float(item.get("ty", 0)),
                    float(item.get("tz", 0))
                )
                self.matrices[num] = M

            self.ordre_produit = [
                int(n) for n in donnees.get("ordre_produit", []) if int(n) in self.matrices
            ]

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

            messagebox.showinfo("Succès", f"{len(self.matrices)} matrice(s) importée(s).")
        except Exception as e:
            messagebox.showerror("Erreur d'importation", f"Impossible de lire le fichier :\n{e}")

    # ==========================================
    # LOGIQUE PAGE MATRICE
    # ==========================================
    def vider_champ_proprement(self, champ, texte_fond):
        champ.delete(0, "end")
        champ.configure(placeholder_text=texte_fond)

    def selectionner_matrice(self, choix):
        if choix == "Aucune" or not self.matrices:
            return
        num = int(choix[1:])
        M = self.matrices[num]
        self.matrice_active = M

        angle_deg = np.degrees(M.angle)
        self.slider_angle.set(angle_deg)
        self.label_repere.configure(text=f"Repère T{num}  |  {angle_deg:.1f}°")
        self.grille_rep.mettre_a_jour(M.rep)
        self.grille_num.mettre_a_jour(M.mat)

    def changer_angle(self, valeur):
        if self.matrice_active is not None:
            num = self.matrice_active.numero
            self.label_repere.configure(text=f"Repère T{num}  |  {valeur:.1f}°")
            self.matrice_active.set_angle(valeur)
            self.grille_num.mettre_a_jour(self.matrice_active.mat)

    def supprimer_matrice(self):
        if self.matrice_active is None:
            return
        num_suppr = self.matrice_active.numero
        del self.matrices[num_suppr]
        if num_suppr in self.ordre_produit:
            self.ordre_produit.remove(num_suppr)

        if self.matrices:
            suivant = sorted(self.matrices.keys())[0]
            liste_noms = [f"T{n}" for n in sorted(self.matrices.keys())]
            self.menu_selection.configure(values=liste_noms)
            self.menu_selection.set(f"T{suivant}")
            self.selectionner_matrice(f"T{suivant}")
        else:
            self.matrice_active = None
            self.menu_selection.configure(values=["Aucune"])
            self.menu_selection.set("Aucune")
            self.label_repere.configure(text="Repère : -")
            self.slider_angle.set(0)
            identite = np.eye(4)
            self.grille_rep.mettre_a_jour(identite)
            self.grille_num.mettre_a_jour(identite)

    def ajouter(self, event=None):
        try:
            num = int(self.entry_repere.get())
        except ValueError:
            messagebox.showwarning("Saisie invalide", "Veuillez entrer un numéro de repère entier.")
            return

        ang = float(self.entry_angle.get() or 0)
        axe = self.axe_menu.get()
        tx = float(self.entry_Tx.get() or 0)
        ty = float(self.entry_Ty.get() or 0)
        tz = float(self.entry_Tz.get() or 0)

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

        self.focus()
        self.vider_champ_proprement(self.entry_repere, "Numéro de repère")
        self.vider_champ_proprement(self.entry_angle, "Angle")
        self.vider_champ_proprement(self.entry_Tx, "Tx")
        self.vider_champ_proprement(self.entry_Ty, "Ty")
        self.vider_champ_proprement(self.entry_Tz, "Tz")

    # ==========================================
    # LOGIQUE PAGE CALCUL MATRICIEL (PRODUIT)
    # ==========================================
    def actualiser_page_produit(self):
        for w in self.zone_chaine.winfo_children():
            w.destroy()

        if not self.ordre_produit:
            lbl_info = customtkinter.CTkLabel(
                self.zone_chaine,
                text="Cliquez sur les matrices disponibles en bas pour composer l'ordre du produit (ex: T1 × T2)",
                text_color="gray70", font=("Arial", 14), height=55
            )
            lbl_info.pack(expand=True, fill="both", padx=15, pady=8)
        else:
            conteneur_chaine = customtkinter.CTkFrame(self.zone_chaine, fg_color="transparent")
            conteneur_chaine.pack(pady=10, padx=10)
            for idx, num in enumerate(self.ordre_produit):
                if idx > 0:
                    customtkinter.CTkLabel(
                        conteneur_chaine, text="×", font=("Arial", 20, "bold")
                    ).pack(side="left", padx=6)

                btn_bloc = customtkinter.CTkButton(
                    conteneur_chaine, text=f"T{num}  ✕", width=90, height=40,
                    fg_color=ORANGE, hover_color=ORANGE_HOVER, text_color="white",
                    font=("Arial", 14, "bold"),
                    command=lambda n=num: self.retirer_de_chaine(n)
                )
                btn_bloc.pack(side="left", padx=6)

        for w in self.zone_sliders_prod.winfo_children():
            w.destroy()

        if self.ordre_produit:
            conteneur_sliders = customtkinter.CTkFrame(self.zone_sliders_prod, fg_color="transparent")
            conteneur_sliders.pack(fill="x", expand=True, padx=10, pady=8)
            conteneur_sliders.grid_columnconfigure(tuple(range(len(self.ordre_produit))), weight=1)

            for idx, num in enumerate(self.ordre_produit):
                M = self.matrices[num]
                deg = np.degrees(M.angle)
                carte = customtkinter.CTkFrame(conteneur_sliders, fg_color="#2b2b2b", corner_radius=8)
                carte.grid(row=0, column=idx, padx=6, sticky="ew")

                lbl_s = customtkinter.CTkLabel(
                    carte, text=f"T{num} ({M.axe_rot}) : {deg:.1f}°", font=("Arial", 12, "bold")
                )
                lbl_s.pack(pady=(6, 2))

                slider = customtkinter.CTkSlider(
                    carte, from_=-180, to=180,
                    command=lambda val, n=num, l=lbl_s: self.slider_produit_bouge(val, n, l)
                )
                slider.set(deg)
                slider.pack(fill="x", padx=12, pady=(2, 8))

        for w in self.zone_reserve.winfo_children():
            w.destroy()

        dispos = [n for n in sorted(self.matrices.keys()) if n not in self.ordre_produit]
        if not dispos:
            customtkinter.CTkLabel(
                self.zone_reserve,
                text="Toutes les matrices créées sont utilisées (ou aucune matrice créée).",
                text_color="gray70", height=50
            ).pack(expand=True, fill="both", pady=6)
        else:
            conteneur_res = customtkinter.CTkFrame(self.zone_reserve, fg_color="transparent")
            conteneur_res.pack(pady=10, padx=15, anchor="w")

            customtkinter.CTkLabel(
                conteneur_res, text="Matrices disponibles :", font=("Arial", 13, "bold")
            ).pack(side="left", padx=(0, 12))

            for num in dispos:
                M = self.matrices[num]
                btn_dispo = customtkinter.CTkButton(
                    conteneur_res, text=f"+ T{num} ({M.axe_rot})", width=95, height=38,
                    fg_color="#2b2b2b", hover_color=ORANGE, border_width=1, border_color=ORANGE,
                    font=("Arial", 13, "bold"),
                    command=lambda n=num: self.ajouter_a_chaine(n)
                )
                btn_dispo.pack(side="left", padx=6)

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

    # ==========================================
    # LOGIQUE PAGE REPRÉSENTATION (2D XZ & 3D)
    # ==========================================
    def changer_mode_vue_rep(self, valeur):
        self.mode_vue_rep = valeur
        if valeur == "2D":
            self.lbl_info_vue.configure(text="Plan XZ dans le repère de R1 (indépendant de θ1)")
        else:
            self.lbl_info_vue.configure(text="Vue 3D interactive (cliquer-glisser pour tourner)")
        self.dessiner_robot()

    def appliquer_zoom_rep(self, facteur):
        self.zoom_rep = np.clip(self.zoom_rep * facteur, 0.25, 8.0)
        self.lbl_zoom.configure(text=f"{int(self.zoom_rep * 100)}%")
        self.dessiner_robot()

    def reset_zoom_rep(self):
        self.zoom_rep = 1.0
        self.lbl_zoom.configure(text="100%")
        self.dessiner_robot()

    def on_scroll_zoom_rep(self, event):
        if event.button == "up":
            self.appliquer_zoom_rep(1.15)
        elif event.button == "down":
            self.appliquer_zoom_rep(0.87)

    def actualiser_page_rep(self):
        for w in self.zone_sliders_rep.winfo_children():
            w.destroy()

        if self.ordre_produit:
            conteneur = customtkinter.CTkFrame(self.zone_sliders_rep, fg_color="transparent")
            conteneur.pack(fill="x", expand=True, padx=10, pady=8)
            conteneur.grid_columnconfigure(tuple(range(len(self.ordre_produit))), weight=1)

            for idx, num in enumerate(self.ordre_produit):
                M = self.matrices[num]
                deg = np.degrees(M.angle)
                carte = customtkinter.CTkFrame(conteneur, fg_color="#2b2b2b", corner_radius=8)
                carte.grid(row=0, column=idx, padx=6, sticky="ew")

                lbl_s = customtkinter.CTkLabel(
                    carte, text=f"T{num} ({M.axe_rot}) : {deg:.1f}°", font=("Arial", 12, "bold")
                )
                lbl_s.pack(pady=(6, 2))

                slider = customtkinter.CTkSlider(
                    carte, from_=-180, to=180,
                    command=lambda val, n=num, l=lbl_s: self.slider_rep_bouge(val, n, l)
                )
                slider.set(deg)
                slider.pack(fill="x", padx=12, pady=(2, 8))
        else:
            customtkinter.CTkLabel(
                self.zone_sliders_rep,
                text="Composez d'abord une chaîne dans l'onglet 'Calcul matriciel' pour visualiser le robot.",
                text_color="gray70", height=45
            ).pack(expand=True, fill="both", pady=6)

        self.dessiner_robot()

    def slider_rep_bouge(self, valeur, num, label_widget):
        M = self.matrices[num]
        M.set_angle(valeur)
        label_widget.configure(text=f"T{num} ({M.axe_rot}) : {valeur:.1f}°")
        self.dessiner_robot()

    def dessiner_robot(self):
        elev, azim = 25, -55
        if self.fig_rep.axes and hasattr(self.fig_rep.axes[0], "elev"):
            elev = self.fig_rep.axes[0].elev
            azim = self.fig_rep.axes[0].azim

        self.fig_rep.clear()

        if not self.ordre_produit:
            ax = self.fig_rep.add_subplot(111)
            ax.set_facecolor("#1e1e1e")
            ax.text(0.5, 0.5, "Aucune chaîne active (page Calcul matriciel)",
                    color="gray", ha="center", va="center", fontsize=13)
            ax.axis("off")
            self.canvas_rep.draw()
            return

        # Calcul des transformations cumulées dans R0
        transforms_R0 = [np.eye(4)]
        T_courant = np.eye(4)
        portee_max = 10.0
        for num in self.ordre_produit:
            M = self.matrices[num]
            T_courant = T_courant @ M.mat
            transforms_R0.append(T_courant.copy())
            portee_max += np.linalg.norm([M.tx, M.ty, M.tz])

        rayon = max(portee_max * 1.15, 15.0) / self.zoom_rep
        L_axe = rayon * 0.14
        pos_effecteur_R0 = transforms_R0[-1][:3, 3]

        if self.mode_vue_rep == "2D":
            ax = self.fig_rep.add_subplot(111)
            ax.set_facecolor("#1e1e1e")

            # Vue XZ dans le repère de R1 (annule la rotation θ1 pour garder le plan latéral)
            T1 = transforms_R0[1]
            R1_inv = np.eye(4)
            R1_inv[:3, :3] = T1[:3, :3].T
            transforms_vue = [np.eye(4)] + [R1_inv @ T for T in transforms_R0[1:]]

            pts_x = [T[0, 3] for T in transforms_vue]
            pts_z = [T[2, 3] for T in transforms_vue]

            ax.plot(pts_x, pts_z, color=ORANGE, linewidth=4.5, zorder=3)
            ax.scatter(pts_x[:-1], pts_z[:-1], color="white", s=55, zorder=4)
            ax.scatter([pts_x[-1]], [pts_z[-1]], color=ORANGE, edgecolor="white", s=95, zorder=5)

            for idx, T in enumerate(transforms_vue):
                ox, oz = T[0, 3], T[2, 3]
                ux, uz = T[0, 0] * L_axe, T[2, 0] * L_axe
                wx, wz = T[0, 2] * L_axe, T[2, 2] * L_axe

                ax.annotate("", xy=(ox + ux, oz + uz), xytext=(ox, oz),
                            arrowprops=dict(arrowstyle="->", color="#e74c3c", lw=2))
                ax.text(ox + ux * 1.18, oz + uz * 1.18, f"x{idx}", color="#e74c3c",
                        fontsize=9, fontweight="bold", ha="center", va="center",
                        bbox=dict(boxstyle="round,pad=0.1", fc="#1e1e1e", ec="none", alpha=0.75))

                ax.annotate("", xy=(ox + wx, oz + wz), xytext=(ox, oz),
                            arrowprops=dict(arrowstyle="->", color="#3498db", lw=2))
                ax.text(ox + wx * 1.18, oz + wz * 1.18, f"z{idx}", color="#3498db",
                        fontsize=9, fontweight="bold", ha="center", va="center",
                        bbox=dict(boxstyle="round,pad=0.1", fc="#1e1e1e", ec="none", alpha=0.75))

                nom_o = "O0 (Base)" if idx == 0 else f"O{idx}"
                ax.text(ox, oz - rayon * 0.06, nom_o, color="white", fontsize=9,
                        fontweight="bold", ha="center", va="top")

                # Arc d'angle autour des axes Y (dans le plan XZ)
                if idx < len(self.ordre_produit):
                    M = self.matrices[self.ordre_produit[idx]]
                    ang_deg = np.degrees(M.angle)
                    if M.axe_rot == "y" and abs(ang_deg) > 1.0:
                        T_prev = transforms_vue[idx]
                        angle_base = np.degrees(np.arctan2(T_prev[2, 0], T_prev[0, 0]))
                        a1 = min(angle_base, angle_base - ang_deg)
                        a2 = max(angle_base, angle_base - ang_deg)
                        arc = Arc((ox, oz), L_axe * 1.3, L_axe * 1.3, angle=0,
                                  theta1=a1, theta2=a2, color="#f1c40f", lw=1.8)
                        ax.add_patch(arc)
                        mid_rad = np.radians((a1 + a2) / 2.0)
                        ax.text(ox + L_axe * 0.95 * np.cos(mid_rad),
                                oz + L_axe * 0.95 * np.sin(mid_rad),
                                f"θ{M.numero}={ang_deg:.0f}°", color="#f1c40f",
                                fontsize=8.5, fontweight="bold")

            ax.set_xlim(-rayon, rayon)
            ax.set_ylim(-rayon * 0.35, rayon * 1.25)
            ax.set_aspect("equal", adjustable="box")
            ax.grid(True, linestyle="--", alpha=0.2, color="gray")
            ax.set_xlabel("Axe X (dans R1)", color="gray")
            ax.set_ylabel("Axe Z", color="gray")
            ax.tick_params(colors="gray", labelsize=8)
            for spine in ax.spines.values():
                spine.set_color("#3a3a3a")

            ax.text(
                0.98, 0.95,
                f"Effecteur (dans R0) : X={pos_effecteur_R0[0]:.1f} | Y={pos_effecteur_R0[1]:.1f} | Z={pos_effecteur_R0[2]:.1f}",
                transform=ax.transAxes, color="white", fontsize=10, fontweight="bold",
                ha="right", va="top", bbox=dict(boxstyle="round,pad=0.4", fc="#2b2b2b", ec=ORANGE)
            )

        else:
            ax = self.fig_rep.add_subplot(111, projection="3d")
            ax.set_facecolor("#1e1e1e")
            ax.view_init(elev=elev, azim=azim)

            xs = [T[0, 3] for T in transforms_R0]
            ys = [T[1, 3] for T in transforms_R0]
            zs = [T[2, 3] for T in transforms_R0]

            ax.plot(xs, ys, zs, color=ORANGE, linewidth=4.5, zorder=3)
            ax.scatter(xs[:-1], ys[:-1], zs[:-1], color="white", s=45, zorder=4)
            ax.scatter([xs[-1]], [ys[-1]], [zs[-1]], color=ORANGE, edgecolor="white", s=85, zorder=5)

            for idx, T in enumerate(transforms_R0):
                o = T[:3, 3]
                for col, c_hex, lettre in [(0, "#e74c3c", "x"), (1, "#2ecc71", "y"), (2, "#3498db", "z")]:
                    v = T[:3, col] * L_axe
                    ax.quiver(o[0], o[1], o[2], v[0], v[1], v[2], color=c_hex, linewidth=1.8)
                    ax.text(o[0] + v[0] * 1.15, o[1] + v[1] * 1.15, o[2] + v[2] * 1.15,
                            f"{lettre}{idx}", color=c_hex, fontsize=8, fontweight="bold")
                ax.text(o[0], o[1], o[2] - L_axe * 0.4, f"O{idx}", color="white", fontsize=8.5, fontweight="bold")

            ax.set_xlim(-rayon, rayon)
            ax.set_ylim(-rayon, rayon)
            ax.set_zlim(-rayon * 0.3, rayon * 1.3)
            ax.set_xlabel("X0", color="gray")
            ax.set_ylabel("Y0", color="gray")
            ax.set_zlabel("Z0", color="gray")
            ax.tick_params(colors="gray", labelsize=8)
            for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
                pane.fill = False
                pane.set_edgecolor("#333333")

            ax.text2D(
                0.98, 0.95,
                f"Effecteur : X={pos_effecteur_R0[0]:.1f} | Y={pos_effecteur_R0[1]:.1f} | Z={pos_effecteur_R0[2]:.1f}",
                transform=ax.transAxes, color="white", fontsize=10, fontweight="bold",
                ha="right", va="top", bbox=dict(boxstyle="round,pad=0.4", fc="#2b2b2b", ec=ORANGE)
            )

        self.fig_rep.tight_layout()
        self.canvas_rep.draw()

    # ==========================================
    # LOGIQUE PAGE CHANGEMENT DE REPÈRE (2D)
    # ==========================================
    def reset_changement_repere(self):
        for cle, sld in self.sliders_chg.items():
            sld.set(0)
        self.labels_chg["angle"].configure(text="Angle θ (°) : 0.0")
        self.labels_chg["tx"].configure(text="Translation Tx : 0.0")
        self.labels_chg["ty"].configure(text="Translation Ty : 0.0")
        self.labels_chg["tz"].configure(text="Translation Tz : 0.0")
        self.maj_changement_repere()

    def slider_chg_bouge(self, valeur, cle, titre_s):
        self.labels_chg[cle].configure(text=f"{titre_s} : {valeur:.1f}")
        self.maj_changement_repere()

    def maj_changement_repere(self):
        axe = self.seg_axe_chg.get()
        ang = self.sliders_chg["angle"].get()
        tx = self.sliders_chg["tx"].get()
        ty = self.sliders_chg["ty"].get()
        tz = self.sliders_chg["tz"].get()

        M = Matrice(1, ang, axe, tx, ty, tz)
        self.grille_chg_rep.mettre_a_jour(M.rep)
        self.grille_chg_num.mettre_a_jour(M.mat)

        # Sélection du plan 2D perpendiculaire à l'axe de rotation
        if axe == "z":
            i_h, i_v = 0, 1
            nom_h, nom_v = "X", "Y"
            self.lbl_plan_chg.configure(text="Plan observé : XY (perpendiculaire à Z)")
        elif axe == "y":
            i_h, i_v = 0, 2
            nom_h, nom_v = "X", "Z"
            self.lbl_plan_chg.configure(text="Plan observé : XZ (perpendiculaire à Y)")
        else:
            i_h, i_v = 1, 2
            nom_h, nom_v = "Y", "Z"
            self.lbl_plan_chg.configure(text="Plan observé : YZ (perpendiculaire à X)")

        self.fig_chg.clear()
        ax = self.fig_chg.add_subplot(111)
        ax.set_facecolor("#1e1e1e")

        o1_h, o1_v = M.mat[i_h, 3], M.mat[i_v, 3]
        portee = max(abs(o1_h), abs(o1_v), 45.0) * 1.45
        L = portee * 0.28

        # Repère de base R0 (pointillés)
        ax.annotate("", xy=(L, 0), xytext=(0, 0),
                    arrowprops=dict(arrowstyle="->", color="#e74c3c", lw=1.8, ls="--"))
        ax.text(L * 1.12, 0, f"{nom_h}0", color="#e74c3c", fontsize=9, fontweight="bold", va="center")

        ax.annotate("", xy=(0, L), xytext=(0, 0),
                    arrowprops=dict(arrowstyle="->", color="#2ecc71", lw=1.8, ls="--"))
        ax.text(0, L * 1.12, f"{nom_v}0", color="#2ecc71", fontsize=9, fontweight="bold", ha="center")

        ax.scatter([0], [0], color="white", s=45, zorder=5)
        ax.text(0, -portee * 0.07, "O0", color="white", fontsize=9, fontweight="bold", ha="center")

        # Vecteur translation O0 -> O1
        if np.hypot(o1_h, o1_v) > 0.5:
            ax.plot([0, o1_h], [0, o1_v], color=ORANGE, lw=2.2, ls=":")

        # Repère mobile R1 (traits pleins épais)
        uh_x, uh_y = M.mat[i_h, i_h] * L, M.mat[i_v, i_h] * L
        uv_x, uv_y = M.mat[i_h, i_v] * L, M.mat[i_v, i_v] * L

        ax.annotate("", xy=(o1_h + uh_x, o1_v + uh_y), xytext=(o1_h, o1_v),
                    arrowprops=dict(arrowstyle="->", color="#e74c3c", lw=2.8))
        ax.text(o1_h + uh_x * 1.15, o1_v + uh_y * 1.15, f"{nom_h}1", color="#e74c3c",
                fontsize=10, fontweight="bold", ha="center", va="center")

        ax.annotate("", xy=(o1_h + uv_x, o1_v + uv_y), xytext=(o1_h, o1_v),
                    arrowprops=dict(arrowstyle="->", color="#2ecc71", lw=2.8))
        ax.text(o1_h + uv_x * 1.15, o1_v + uv_y * 1.15, f"{nom_v}1", color="#2ecc71",
                fontsize=10, fontweight="bold", ha="center", va="center")

        ax.scatter([o1_h], [o1_v], color=ORANGE, edgecolor="white", s=70, zorder=6)
        ax.text(o1_h, o1_v - portee * 0.08, f"O1 ({o1_h:.1f}, {o1_v:.1f})",
                color="white", fontsize=9.5, fontweight="bold", ha="center")

        # Arc d'angle θ
        if abs(ang) > 1.0:
            ang_visuel = -ang if axe == "y" else ang
            a1, a2 = min(0, ang_visuel), max(0, ang_visuel)
            arc = Arc((o1_h, o1_v), L * 1.1, L * 1.1, angle=0, theta1=a1, theta2=a2, color="#f1c40f", lw=2)
            ax.add_patch(arc)
            mid_rad = np.radians((a1 + a2) / 2.0)
            ax.text(o1_h + L * 0.85 * np.cos(mid_rad), o1_v + L * 0.85 * np.sin(mid_rad),
                    f"θ={ang:.0f}°", color="#f1c40f", fontsize=9, fontweight="bold")

        ax.set_xlim(-portee, portee)
        ax.set_ylim(-portee, portee)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, linestyle="--", alpha=0.2, color="gray")
        ax.set_title(f"Projection 2D — Rotation autour de {axe.upper()} (θ = {ang:.1f}°)",
                     color="white", fontsize=11, fontweight="bold", pad=10)
        ax.set_xlabel(f"Axe {nom_h}0", color="gray")
        ax.set_ylabel(f"Axe {nom_v}0", color="gray")
        ax.tick_params(colors="gray", labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#3a3a3a")

        self.fig_chg.tight_layout()
        self.canvas_chg.draw()


if __name__ == "__main__":
    app = App()
    app.mainloop()

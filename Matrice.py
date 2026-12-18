import numpy as np
import sympy as sp

class Matrice:
    def __init__(self, numero, angle=None, axe=None, Tx=0, Ty=0, Tz=0):
        self.numero = numero
        self.angle = np.radians(angle) if angle is not None else 0
        self.axe_rot = axe.lower() if axe else None
        self.tx = Tx if Tx is not None else 0
        self.ty = Ty if Ty is not None else 0
        self.tz = Tz if Tz is not None else 0

        self.mat = np.eye(4, 4)
        self.Calculer()
        self.Translation(self.tx, self.ty, self.tz)
        self.rep = self.Representation()

    def Calculer(self):
        self.mat[:3, :3] = np.eye(3)

        if self.axe_rot is None:
            return

        c = np.cos(self.angle)
        s = np.sin(self.angle)

        if self.axe_rot == 'x':
            self.mat[1, 1] = c
            self.mat[1, 2] = -s
            self.mat[2, 1] = s
            self.mat[2, 2] = c
        elif self.axe_rot == 'y':
            self.mat[0, 0] = c
            self.mat[0, 2] = s
            self.mat[2, 0] = -s
            self.mat[2, 2] = c
        elif self.axe_rot == 'z':
            self.mat[0, 0] = c
            self.mat[0, 1] = -s
            self.mat[1, 0] = s
            self.mat[1, 1] = c
        else:
            raise ValueError("Axe invalide")

    def Representation(self):
        L = sp.Symbol(f"L{self.numero}")
        θ = sp.Symbol(f"θ{self.numero}")
        c = sp.cos(θ)
        s = sp.sin(θ)

        mat_rep = sp.eye(4)

        if self.axe_rot == 'x':
            mat_rep[1, 1] = c
            mat_rep[1, 2] = -s
            mat_rep[2, 1] = s
            mat_rep[2, 2] = c
        elif self.axe_rot == 'y':
            mat_rep[0, 0] = c
            mat_rep[0, 2] = s
            mat_rep[2, 0] = -s
            mat_rep[2, 2] = c
        elif self.axe_rot == 'z':
            mat_rep[0, 0] = c
            mat_rep[0, 1] = -s
            mat_rep[1, 0] = s
            mat_rep[1, 1] = c

        Vect = sp.Matrix([
            L if self.tx != 0 else 0,
            L if self.ty != 0 else 0,
            L if self.tz != 0 else 0,
            0
        ])
        Rotation = mat_rep * Vect
        mat_rep[0, 3] = Rotation[0]
        mat_rep[1, 3] = Rotation[1]
        mat_rep[2, 3] = Rotation[2]
        return mat_rep

    def Translation(self, tx, ty, tz):
        Vect = np.array([tx, ty, tz, 0])
        Rotation = self.mat @ Vect
        self.mat[0, 3] = Rotation[0]
        self.mat[1, 3] = Rotation[1]
        self.mat[2, 3] = Rotation[2]

    def Produit(self, autre_matrice):
        prd = Matrice(numero=0)
        prd.mat = self.mat @ autre_matrice.mat
        prd.rep = sp.trigsimp(self.rep * autre_matrice.rep)
        return prd

    def set_angle(self, nouvel_angle):
        self.angle = np.radians(nouvel_angle)
        self.Calculer()
        self.Translation(self.tx, self.ty, self.tz)

    def set_axe(self, nouvel_axe):
        self.axe_rot = nouvel_axe.lower() if nouvel_axe else None
        self.Calculer()
        self.Translation(self.tx, self.ty, self.tz)
        self.rep = self.Representation()

    def show(self):
        print(np.array(self.rep))
        print(np.round(self.mat, 4))

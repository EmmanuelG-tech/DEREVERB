"""Interface : glisser-déposer la référence et l'enregistrement pour analyser la pièce.

Installation (une seule fois) : python -m pip install tkinterdnd2
Lancement                     : python interface.py
"""
import os
import tkinter as tk
import warnings
from math import gcd
from tkinter import filedialog

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from scipy.io import wavfile
from scipy.signal import resample_poly

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:  # sans le module, on peut encore cliquer pour choisir un fichier
    DND_FILES = TkinterDnD = None

GRIS, BLEU, VERT, ROUGE = "#f3f4f6", "#dbeafe", "#dcfce7", "#b91c1c"
SEUIL_PIC = 15  # pic de h / valeur efficace de h : en dessous, résultat douteux


# ---------- Calcul ----------

def charger_wav(chemin):
    """Renvoie (fs, signal mono en float dans [-1, 1])."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", wavfile.WavFileWarning)
        fs, x = wavfile.read(chemin)
    if x.ndim == 2:
        x = x[:, 0]  # un seul canal
    if x.dtype == np.uint8:
        x = (x.astype(float) - 128) / 128
    elif np.issubdtype(x.dtype, np.integer):
        x = x / -float(np.iinfo(x.dtype).min)
    else:
        x = x.astype(float)
    if not np.any(x):
        raise ValueError("le fichier est vide ou silencieux")
    return fs, x


def analyser(fs_ref, ref, fs_son, son):
    """Renvoie f, Y (bruit * pièce), H (pièce), t, h (pic placé à t = 0), qualité."""
    if fs_son != fs_ref:
        g = gcd(fs_son, fs_ref)
        son = resample_poly(son, fs_ref // g, fs_son // g)
    N = len(ref) + len(son) - 1
    X = np.fft.rfft(ref, N)
    Y = np.fft.rfft(son, N)
    P = np.abs(X) ** 2
    H = Y * np.conj(X) / (P + 1e-2 * P.mean())
    h = np.fft.irfft(H, N)
    pic = int(np.argmax(np.abs(h)))
    qualite = np.abs(h[pic]) / np.sqrt(np.mean(h ** 2))
    avant = min(int(0.05 * fs_ref), N // 2)
    h = np.roll(h, avant - pic)
    t = (np.arange(N) - avant) / fs_ref
    return np.fft.rfftfreq(N, 1 / fs_ref), Y, H, t, h, qualite


# ---------- Interface ----------

class Zone(tk.Label):
    """Zone de dépôt : accepte un fichier glissé ou un clic."""

    def __init__(self, parent, titre, app):
        super().__init__(parent, bg=GRIS, relief="groove", bd=2, height=5,
                         font=("Segoe UI", 11), cursor="hand2")
        self.titre, self.app, self.donnees = titre, app, None
        self.afficher("Dépose un fichier .wav ici\nou clique pour le choisir")
        self.bind("<Button-1>", self.parcourir)
        if DND_FILES:
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<DropEnter>>", self.survol)
            self.dnd_bind("<<DropLeave>>", self.sortie)
            self.dnd_bind("<<Drop>>", self.depot)

    def afficher(self, texte):
        self.config(text=f"{self.titre}\n\n{texte}")

    def couleur(self):
        self.config(bg=VERT if self.donnees else GRIS)

    def survol(self, event):
        self.config(bg=BLEU)
        return event.action

    def sortie(self, event):
        self.couleur()
        return event.action

    def depot(self, event):
        self.couleur()
        # splitlist gère les chemins contenant des espaces
        self.app.recevoir(self, self.tk.splitlist(event.data))
        return event.action

    def parcourir(self, _event):
        chemin = filedialog.askopenfilename(title=self.titre, filetypes=[("Audio WAV", "*.wav")])
        if chemin:
            self.app.recevoir(self, [chemin])

    def charger(self, chemin):
        fs, x = charger_wav(chemin)
        self.donnees = fs, x
        self.afficher(f"{os.path.basename(chemin)}\n{len(x) / fs:.2f} s, {fs} Hz")
        self.couleur()


class App:
    def __init__(self, racine):
        self.racine = racine
        racine.title("Analyse de la réverbération")
        racine.geometry("1000x800")

        haut = tk.Frame(racine)
        haut.pack(fill="x", padx=10, pady=10)
        self.ref = Zone(haut, "RÉFÉRENCE (bruit blanc joué)", self)
        self.son = Zone(haut, "ENREGISTREMENT (micro)", self)
        self.ref.pack(side="left", expand=True, fill="x", padx=(0, 5))
        self.son.pack(side="left", expand=True, fill="x", padx=(5, 0))

        self.message = tk.Label(racine, font=("Segoe UI", 10), wraplength=960)
        self.message.pack(fill="x", padx=10)
        if DND_FILES:
            self.dire("Dépose tes deux fichiers pour lancer l'analyse.")
        else:
            self.dire("Glisser-déposer inactif : lance « python -m pip install tkinterdnd2 ». "
                      "Tu peux quand même cliquer sur les zones.", erreur=True)

        self.figure = Figure(layout="constrained")
        self.toile = FigureCanvasTkAgg(self.figure, racine)
        NavigationToolbar2Tk(self.toile, racine).pack(side="bottom", fill="x")
        self.toile.get_tk_widget().pack(expand=True, fill="both", padx=10, pady=5)

    def dire(self, texte, erreur=False):
        self.message.config(text=texte, fg=ROUGE if erreur else "black")

    def recevoir(self, zone, chemins):
        """Un fichier va dans la zone visée ; un deuxième va dans l'autre zone."""
        autre = self.son if zone is self.ref else self.ref
        erreurs = []
        for cible, chemin in zip((zone, autre), chemins):
            try:
                cible.charger(chemin)
            except Exception as e:
                erreurs.append(f"{os.path.basename(chemin)} illisible (WAV attendu) : {e}")
        if erreurs:
            self.dire("\n".join(erreurs), erreur=True)
        elif self.ref.donnees and self.son.donnees:
            self.tracer()
        else:
            self.dire("Il manque encore un fichier.")

    def tracer(self):
        f, Y, H, t, h, qualite = analyser(*self.ref.donnees, *self.son.donnees)
        self.figure.clear()
        a, b, c = self.figure.subplots(3, 1)
        for ax, S, titre in ((a, Y, "Bruit * pièce (Y)"), (b, H, "Pièce (H)")):
            ax.semilogx(f[1:], 20 * np.log10(np.abs(S[1:]) + 1e-12), lw=0.5)
            ax.set(title=titre, xlabel="Fréquence (Hz)", ylabel="dB", xlim=(20, f[-1]))
            ax.grid(alpha=0.3)
        c.plot(t, h, lw=0.7)
        c.set(title="Réponse impulsionnelle h(t), pic principal à t = 0",
              xlabel="Temps (s)", xlim=(t[0], min(1.5, t[-1])))
        c.grid(alpha=0.3)
        self.toile.draw_idle()
        if qualite < SEUIL_PIC:
            self.dire("Attention : pas de pic net dans h(t). L'enregistrement ne correspond "
                      "probablement pas à cette référence, H n'est pas fiable.", erreur=True)
        else:
            self.dire("Analyse terminée.")


if __name__ == "__main__":
    fenetre = TkinterDnD.Tk() if TkinterDnD else tk.Tk()
    App(fenetre)
    fenetre.mainloop()

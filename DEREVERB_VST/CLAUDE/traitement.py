"""Usage : python traitement.py entree.wav sortie.wav mode

Le programme en C lance ce script. Code de retour : 0 = OK, 1 = erreur.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import istft, stft


def souffle(x, fs, duree_bruit=0.5, g_min=0.1, n=2048):
    """Filtre de Wiener. Les `duree_bruit` premières secondes ne doivent contenir que du bruit."""
    hop = n // 4
    _, _, X = stft(x, fs, nperseg=n, noverlap=n - hop)
    P = np.abs(X) ** 2
    # On saute les 2 premières trames, faussées par le bord du signal
    fin = max(3, int(duree_bruit * fs / hop) - 1)
    bruit = P[:, 2:fin].mean(axis=1, keepdims=True)
    # Puissance lissée dans le temps (causal), pour limiter le "bruit musical"
    lisse = np.empty_like(P)
    etat = P[:, 0]
    for m in range(P.shape[1]):
        etat = 0.6 * etat + 0.4 * P[:, m]
        lisse[:, m] = etat
    G = np.maximum(1 - bruit / np.maximum(lisse, 1e-20), g_min)
    _, y = istft(G * X, fs, nperseg=n, noverlap=n - hop)
    return y[: len(x)]


MODES = {"souffle": souffle}


def lire(chemin):
    fs, x = wavfile.read(chemin)
    if x.dtype == np.uint8:
        x = (x.astype(np.float64) - 128) / 128
    elif np.issubdtype(x.dtype, np.integer):
        x = x / float(2 ** (8 * x.dtype.itemsize - 1))
    return fs, np.asarray(x, dtype=np.float64)


def main():
    if len(sys.argv) != 4 or sys.argv[3] not in MODES:
        raise ValueError(f"usage : traitement.py entree.wav sortie.wav {'|'.join(MODES)}")
    entree, sortie, mode = sys.argv[1:]
    fs, x = lire(entree)
    if len(x) < fs:
        raise ValueError("le fichier doit durer au moins 1 seconde")
    canaux = x[:, None] if x.ndim == 1 else x
    y = np.stack([MODES[mode](c, fs) for c in canaux.T], axis=1)
    wavfile.write(sortie, fs, y.squeeze().astype(np.float32))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Erreur : {e}", file=sys.stderr)
        sys.exit(1)

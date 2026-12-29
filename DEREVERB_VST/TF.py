
import numpy as np
import math
import matplotlib.pyplot as plt
import pyfftw as tf
import pyfftw.interfaces.numpy_fft as fft
"""
print(np.__version__)


n = 200

# definition de a

x = np.linspace(0, 2*math.pi, n)
a = (np.exp(20*1j*x)+np.random.normal(0, 10, len(x)))*np.sin(500*x+30.5)
b=np.zeros(n)
b[20]=1

A = np.fft.fftshift(np.fft.fft(a))
B=np.fft.fftshift(fft.fft(a))

# visualisation de A
# on ajoute a droite la valeur de gauche pour la periodicite
plt.subplot(3,1,1)
EQM=np.sum(np.abs(A-B)**2)/n
plt.plot(np.abs(A))
plt.title('Transformée de Fourier de a')
plt.xlabel('frequence')
plt.subplot(3,1,2)
plt.plot(np.abs(B))
plt.title('Transformée de Fourier de a')
plt.xlabel('frequence')
plt.subplot(3,1,3)
plt.plot(np.abs(B)-np.abs(A))
plt.title('Transformée de Fourier de a')
plt.xlabel('frequence')

plt.tight_layout()
plt.show()
print ("Erreur Quadratique Moyenne entre les deux TF : ",EQM)

"""
#importation du fichier audio de référence
from scipy.io import wavfile
fs, audio = wavfile.read("reference_audio.wav")
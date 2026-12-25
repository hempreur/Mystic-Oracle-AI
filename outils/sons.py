"""Fabrique les sons de l'application par synthèse. Aucun enregistrement extérieur n'est utilisé.

Usage : python outils/sons.py (nécessite numpy).
"""

import wave
from pathlib import Path

import numpy as np

SORTIE = Path(__file__).resolve().parents[1] / "mystic_oracle/ressources/sons"
F = 22050
alea = np.random.default_rng(61)


def ecrire(nom, signal, crete):
    signal = signal / np.abs(signal).max() * crete
    SORTIE.mkdir(parents=True, exist_ok=True)
    with wave.open(str(SORTIE / f"{nom}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(F)
        f.writeframes((signal * 32767).astype("<i2").tobytes())


def bruit(n, bas, haut, pente=0.0):
    """Bruit filtré dans le domaine fréquentiel : il est périodique, donc il boucle sans raccord audible."""
    f = np.fft.rfftfreq(n, 1 / F)
    spectre = np.fft.rfft(alea.standard_normal(n))
    gain = 1 / (1 + (bas / np.maximum(f, 1)) ** 4) / (1 + (f / haut) ** 4) * np.maximum(f, 20) ** -pente
    x = np.fft.irfft(spectre * gain, n)
    return x / x.std()


def ajouter(piste, son, instant):
    """Ajoute un son en repliant sa fin au début, pour une boucle continue."""
    i = (int(instant * F) + np.arange(len(son))) % len(piste)
    np.add.at(piste, i, son)


def frottement(duree, bas, haut, attaque):
    n = int(duree * F)
    t = np.arange(n) / F
    return bruit(n, bas, haut) * np.minimum(t / attaque, 1) * np.exp(-t / (duree * 0.28))


def note(frequence, duree, amorti):
    t = np.arange(int(duree * F)) / F
    x = sum(np.sin(2 * np.pi * frequence * k * t) * np.exp(-t * k / amorti) / k ** 1.7 for k in range(1, 6))
    return x * np.minimum(t / 0.006, 1) * np.minimum((duree - t) / 0.2, 1)


def principal():
    ecrire("pose", frottement(0.16, 500, 3800, 0.004), 0.5)
    ecrire("retourne", np.concatenate([frottement(0.1, 1200, 6000, 0.03), frottement(0.14, 500, 3500, 0.003)]), 0.45)
    melange = np.zeros(int(1.45 * F))
    for tour in range(3):
        for k in range(22):
            ajouter(melange, frottement(0.05, 900, 5500, 0.002) * alea.uniform(0.4, 1), tour * 0.46 + k * 0.0125 + alea.uniform(0, 0.004))
    ecrire("melange", melange, 0.5)

    duree = 32
    n = duree * F
    t = np.arange(n) / F
    # Nuit : accords tenus. Chaque fréquence est arrondie à un nombre entier de périodes sur la boucle.
    def tenue(f):
        return np.sin(2 * np.pi * round(f * duree) / duree * t)
    nuit = np.zeros(n)
    for i, accord in enumerate(((110, 164.8, 220, 277.2), (92.5, 138.6, 220, 277.2), (73.4, 146.8, 220, 329.6), (82.4, 164.8, 246.9, 329.6))):
        centre = (i + 0.5) * duree / 4
        ecart = np.abs((t - centre + duree / 2) % duree - duree / 2)
        enveloppe = np.cos(np.clip(ecart / (duree / 4), 0, 1) * np.pi / 2) ** 2
        for f in accord:
            nuit += enveloppe * (tenue(f) + tenue(f + 0.4) + 0.25 * tenue(2 * f)) / (f / 110) ** 0.6
    for instant in alea.uniform(0, duree, 9):
        ajouter(nuit, note(alea.choice([880, 1108.7, 1318.5]), 4, 1.1) * 0.35, instant)
    ecrire("nuit", nuit, 0.42)
    harpe = np.zeros(n)
    gamme = [146.8, 164.8, 196, 220, 246.9, 293.7, 329.6, 392, 440, 493.9]
    rang = 4
    for k in range(40):
        rang = int(np.clip(rang + alea.integers(-2, 3), 0, 9))
        ajouter(harpe, note(gamme[rang], 4.5, 1.3) * alea.uniform(0.5, 1), k * 0.8)
        if k % 5 == 0:
            ajouter(harpe, note(gamme[rang % 5] / 2, 6, 2) * 0.9, k * 0.8)
    ecrire("harpe", harpe, 0.42)
    pluie = bruit(n, 500, 5200, 0.35) * (1 + 0.15 * np.sin(2 * np.pi * 2 * t / duree))
    for instant in alea.uniform(0, duree, 900):
        ajouter(pluie, note(alea.uniform(1400, 3600), 0.21, 0.012) * alea.uniform(0.5, 2.2), instant)
    ecrire("pluie", pluie, 0.4)
    feu = bruit(n, 40, 420, 0.5) * (1 + 0.3 * np.sin(2 * np.pi * 5 * t / duree) * np.sin(2 * np.pi * 3 * t / duree))
    for instant in alea.uniform(0, duree, 260):
        ajouter(feu, frottement(0.03, 800, 6500, 0.001) * alea.exponential(1.3), instant)
    ecrire("feu", feu, 0.5)


if __name__ == "__main__":
    principal()

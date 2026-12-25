"""Mesure, sur un vrai bureau Windows, ce qui traverse la fenêtre : python tests/controle_transparence.py EXE dossier

Un fond uni est placé derrière l'application, d'abord noir puis blanc. L'écart mesuré donne l'opacité réelle.
"""

import ctypes
import subprocess
import sys
import time
import tkinter
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab


def principal(exe: str, sortie: Path) -> int:
    ctypes.windll.user32.SetProcessDPIAware()
    sortie.mkdir(parents=True, exist_ok=True)
    fond = tkinter.Tk()
    fond.overrideredirect(True)
    fond.geometry(f"{fond.winfo_screenwidth()}x{fond.winfo_screenheight()}+0+0")
    fond.update()
    app = subprocess.Popen([exe])

    def attendre(secondes):
        fin = time.monotonic() + secondes
        while time.monotonic() < fin:
            fond.update()
            time.sleep(0.05)
    attendre(12)
    assert app.poll() is None, "l'application s'est fermée"
    poignee = ctypes.windll.user32.FindWindowW(None, "Mystic Oracle AI")
    assert poignee, "fenêtre introuvable"
    zone = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(poignee, ctypes.byref(zone))
    print("fenêtre :", zone.left, zone.top, zone.right - zone.left, zone.bottom - zone.top)
    ctypes.windll.user32.SetForegroundWindow(poignee)
    # Bord droit de la barre de titre : seulement le fond de la fenêtre. Plus un point du bureau, comme témoin.
    points = {"fenetre": (zone.left + (zone.right - zone.left) // 2 + 100, zone.top + 25), "menu": (zone.left + 6, zone.top + 300)}
    mesures = {}
    for couleur in ("black", "white"):
        fond.configure(bg=couleur)
        attendre(2)
        image = ImageGrab.grab()
        image.save(sortie / f"bureau-{couleur}.png")
        mesures[couleur] = {nom: image.getpixel(p) for nom, p in points.items()}
    print(mesures)
    correct = True
    for nom in points:
        ecart = sum(b - a for a, b in zip(mesures["black"][nom], mesures["white"][nom], strict=True)) / 3 / 255
        print(f"{nom} : {ecart:.0%} du bureau est visible à travers")
        correct &= 0.08 < ecart < 0.20  # réglage par défaut : 14 %
    ctypes.windll.user32.PostMessageW(poignee, 0x0010, 0, 0)  # WM_CLOSE
    for _ in range(100):
        if app.poll() is not None:
            break
        attendre(0.1)
    else:
        app.kill()
        print("l'application ne se ferme pas")
        correct = False
    return 0 if correct else 1


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1], Path(sys.argv[2])))

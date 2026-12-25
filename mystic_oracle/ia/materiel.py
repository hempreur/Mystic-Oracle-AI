"""Détection du matériel et choix d'un modèle adapté."""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
import sys

from ..chemins import DONNEES, lire_json


def _ram_go() -> float:
    if sys.platform == "win32":
        class Etat(ctypes.Structure):
            _fields_ = [("taille", ctypes.c_ulong), ("charge", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ("total", "libre", "tp", "lp", "tv", "lv", "le")]
        etat = Etat()
        etat.taille = ctypes.sizeof(Etat)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(etat))
        return round(etat.total / 2**30, 1)
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except (ValueError, OSError, AttributeError):
        return 0.0


def _gpus_windows() -> list[dict]:
    """Lit le registre : fonctionne pour NVIDIA, AMD et Intel, au-delà de la limite de 4 Go de WMI."""
    import winreg
    cartes = []
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        racine = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base)
    except OSError:
        return cartes
    with racine:
        for i in range(32):
            try:
                with winreg.OpenKey(racine, f"{i:04d}") as cle:
                    nom = winreg.QueryValueEx(cle, "DriverDesc")[0]
                    try:
                        memoire = int(winreg.QueryValueEx(cle, "HardwareInformation.qwMemorySize")[0])
                    except (OSError, TypeError, ValueError):
                        memoire = 0
                    if "basic" not in nom.lower() and "remote" not in nom.lower():
                        cartes.append({"nom": nom, "vram_go": round(memoire / 2**30, 1)})
            except OSError:
                continue
    return cartes


def _gpus_nvidia() -> list[dict]:
    outil = shutil.which("nvidia-smi")
    if not outil:
        return []
    options = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
    try:
        sortie = subprocess.run([outil, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=5, check=True, **options).stdout
        lignes = [ligne.rsplit(",", 1) for ligne in sortie.strip().splitlines()]
        return [{"nom": n.strip(), "vram_go": round(float(m) / 1024, 1)} for n, m in lignes]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def detecter() -> dict:
    gpus = _gpus_nvidia()
    if sys.platform == "win32":
        connus = {g["nom"] for g in gpus}
        gpus += [g for g in _gpus_windows() if g["nom"] not in connus]
    gpus = list({g["nom"]: g for g in gpus}.values())
    gpus.sort(key=lambda g: -g["vram_go"])
    principal = gpus[0] if gpus else None
    marque = ""
    if principal:
        nom = principal["nom"].lower()
        marque = "NVIDIA" if "nvidia" in nom or "geforce" in nom else "AMD" if "amd" in nom or "radeon" in nom \
            else "Intel" if "intel" in nom else ""
    return {"ram_go": _ram_go(), "coeurs": os.cpu_count() or 1, "gpus": gpus, "marque": marque,
            "vram_go": principal["vram_go"] if principal else 0.0,
            "systeme": f"{platform.system()} {platform.release()}"}


def catalogue() -> list[dict]:
    return lire_json(DONNEES / "modeles_ia.json")


def recommander_modele(materiel: dict) -> str:
    """Le plus capable des modèles tenant en mémoire vidéo ; à défaut, un modèle léger pour le processeur."""
    ram, vram = materiel["ram_go"] + 0.8, materiel["vram_go"] + 0.3
    if vram >= 12 and ram >= 24:
        return "qwen3:14b"
    if vram >= 7.5 and ram >= 12:
        return "qwen3:8b"
    if ram >= 8:
        return "qwen3:4b-instruct"
    return "qwen3:1.7b"

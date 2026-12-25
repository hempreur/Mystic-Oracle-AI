"""Rappel quotidien de la carte du jour, confié au Planificateur de tâches de Windows.

Rien ne tourne en arrière-plan : Windows lance « --rappel » à l'heure choisie, et la tâche est retirée
dès que l'on désactive le rappel ou que l'on désinstalle l'application.
"""

from __future__ import annotations

import getpass
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

DELAI = 20


class ErreurRappel(RuntimeError):
    pass


def disponible() -> bool:
    return sys.platform == "win32"


def nom_tache() -> str:
    """Un nom par compte Windows. L'installateur le reconstruit à l'identique pour supprimer la tâche."""
    return f"Mystic Oracle AI - carte du jour ({getpass.getuser()})"


def commande() -> tuple[str, str]:
    if getattr(sys, "frozen", False):
        return sys.executable, "--rappel"
    lanceur = Path(__file__).resolve().parents[2] / "lancer.py"
    return str(Path(sys.executable).with_name("pythonw.exe")), f'"{lanceur}" --rappel'


def xml_tache(heure: str) -> str:
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", heure):
        raise ErreurRappel("Indiquez l'heure sous la forme 08:30.")
    programme, arguments = commande()
    compte = "\\".join(x for x in (os.environ.get("USERDOMAIN", ""), getpass.getuser()) if x)
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Propose la carte du jour de Mystic Oracle AI.</Description></RegistrationInfo>
  <Triggers><CalendarTrigger><StartBoundary>2026-01-01T{heure}:00</StartBoundary><Enabled>true</Enabled>
    <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>{escape(compte)}</UserId><LogonType>InteractiveToken</LogonType>
    <RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT12H</ExecutionTimeLimit></Settings>
  <Actions Context="Author"><Exec><Command>{escape(programme)}</Command><Arguments>{escape(arguments)}</Arguments></Exec></Actions>
</Task>"""


def _schtasks(*arguments: str) -> subprocess.CompletedProcess:
    if not disponible():
        raise ErreurRappel("Le rappel utilise le Planificateur de tâches : il n'existe que sous Windows.")
    try:
        return subprocess.run(["schtasks", *arguments], capture_output=True, timeout=DELAI, check=False,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as err:
        raise ErreurRappel("Le Planificateur de tâches de Windows ne répond pas.") from err


def activer(heure: str, nom: str = "") -> None:
    contenu = xml_tache(heure)
    descripteur, chemin = tempfile.mkstemp(suffix=".xml")
    try:
        with os.fdopen(descripteur, "w", encoding="utf-16") as fichier:
            fichier.write(contenu)
        resultat = _schtasks("/Create", "/F", "/TN", nom or nom_tache(), "/XML", chemin)
    finally:
        Path(chemin).unlink(missing_ok=True)
    if resultat.returncode:
        raise ErreurRappel("Windows a refusé de créer le rappel. Un réglage de votre ordinateur l'interdit peut-être.")


def existe(nom: str = "") -> bool:
    return disponible() and _schtasks("/Query", "/TN", nom or nom_tache()).returncode == 0


def desactiver(nom: str = "") -> None:
    if existe(nom) and _schtasks("/Delete", "/F", "/TN", nom or nom_tache()).returncode:
        raise ErreurRappel("Windows n'a pas pu retirer le rappel. Vous pouvez le supprimer dans le Planificateur de tâches.")

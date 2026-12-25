"""Petite fenêtre du rappel quotidien (« --rappel »). Elle ne s'ouvre pas si la carte du jour est déjà tirée."""

from __future__ import annotations

import sys
from datetime import date

from PySide6.QtCore import QObject, QProcess, QUrl, Slot
from PySide6.QtGui import QFontDatabase, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from .chemins import DONNEES, RESSOURCES, dossier_utilisateur
from .stockage.base import Base
from .stockage.sauvegarde import NOM_BASE


def etat() -> tuple[bool, str]:
    """Indique si la carte du jour reste à tirer, et pour qui."""
    chemin = dossier_utilisateur() / NOM_BASE
    if not chemin.exists():
        return True, ""
    base = Base(chemin)
    try:
        reglages = base.reglages()
        qui = reglages["personne"]
        return (bool(reglages["rappel"]) and base.carte_du_jour(date.today().isoformat(), qui) is None,
                base.personne(qui).get("nom", ""))
    finally:
        base.fermer()


class Rappel(QObject):
    @Slot(result=bool)
    def encoreUtile(self) -> bool:
        return etat()[0]

    @Slot()
    def decouvrir(self) -> None:
        """Ouvre l'application, ou ramène au premier plan celle qui est déjà ouverte."""
        lanceur = [] if getattr(sys, "frozen", False) else [sys.argv[0]]
        QProcess.startDetached(sys.executable, [*lanceur, "--page", "jour"])
        QGuiApplication.quit()


def executer(arguments: list[str]) -> int:
    utile, nom = etat()
    if not utile:
        return 0
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MysticOracleAI.Application")
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(arguments)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(RESSOURCES / "images/icone.png")))
    for police in sorted((RESSOURCES / "polices").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(police))
    pont, moteur = Rappel(), QQmlApplicationEngine()
    racine = moteur.rootContext()
    racine.setContextProperty("rappel", pont)
    racine.setContextProperty("prenom", nom)
    racine.setContextProperty("dosCarte", QUrl.fromLocalFile(str(DONNEES / "decks/oracle61/dos.png")))
    racine.setContextProperty("ressources", QUrl.fromLocalFile(str(RESSOURCES)).toString())
    moteur.load(QUrl.fromLocalFile(str(RESSOURCES.parent / "interface/qml/Rappel.qml")))
    if not moteur.rootObjects():
        return 1
    code = app.exec()
    del moteur
    return code

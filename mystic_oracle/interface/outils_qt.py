"""Petits outils partagés entre les objets exposés à QML."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QUrl, Signal, Slot


def url(chemin: Path | None) -> str:
    return QUrl.fromLocalFile(str(chemin)).toString() if chemin else ""


def chemin_local(adresse: str) -> Path:
    u = QUrl(adresse)
    return Path(u.toLocalFile() if u.isLocalFile() else adresse)


class Tache(QObject):
    """Exécute une fonction hors du fil graphique et rapporte ses résultats dans le fil graphique.

    Les fonctions de rappel sont conservées ici au lieu d'être branchées sur des signaux : pour une fonction ordinaire,
    PySide crée un récepteur caché, dont la destruction avec la tâche faisait parfois planter l'application sous Windows.
    """

    _evenement = Signal(str, object)

    def __init__(self, parent: QObject, fonction: Callable, progres=None, reussie=None, echouee=None):
        super().__init__(parent)
        self._rappels = {"progres": progres, "reussie": reussie, "echouee": echouee}
        self._evenement.connect(self._recevoir, Qt.ConnectionType.QueuedConnection)
        self._fonction = fonction
        self._fil = threading.Thread(target=self._executer, daemon=True)

    def lancer(self) -> Tache:
        self._fil.start()
        return self

    @Slot(str, object)
    def _recevoir(self, genre: str, valeur) -> None:
        rappel = self._rappels[genre]
        try:
            if rappel:
                rappel(valeur)
        finally:
            if genre != "progres":
                self._fil.join()  # le fil vient d'émettre : il doit avoir fini avant la destruction de l'objet
                self._rappels = dict.fromkeys(self._rappels)
                self.deleteLater()

    def _executer(self) -> None:
        try:
            resultat = self._fonction(lambda valeur: self._emettre("progres", valeur))
        except Exception as err:  # noqa: BLE001 - toute erreur doit revenir à l'interface
            self._emettre("echouee", err)
        else:
            self._emettre("reussie", resultat)

    def _emettre(self, genre: str, valeur) -> None:
        try:
            self._evenement.emit(genre, valeur)
        except RuntimeError:
            pass  # la fenêtre a été fermée entre-temps

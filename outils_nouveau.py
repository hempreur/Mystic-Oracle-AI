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
    """Exécute une fonction hors du fil graphique et rapporte ses résultats dans le fil graphique."""

    progres = Signal(object)
    reussie = Signal(object)
    echouee = Signal(object)

    def __init__(self, parent: QObject, fonction: Callable, progres=None, reussie=None, echouee=None):
        super().__init__(parent)
        file = Qt.ConnectionType.QueuedConnection
        if progres:
            self.progres.connect(progres, file)
        if reussie:
            self.reussie.connect(reussie, file)
        if echouee:
            self.echouee.connect(echouee, file)
        self.reussie.connect(self._ranger, file)
        self.echouee.connect(self._ranger, file)
        self._fonction = fonction
        self._fil = threading.Thread(target=self._executer, daemon=True)

    @Slot(object)
    def _ranger(self, _) -> None:
        """Attend la fin du fil avant de détruire l'objet : il peut être encore en train d'émettre son résultat."""
        self._fil.join()
        self.deleteLater()

    def lancer(self) -> Tache:
        self._fil.start()
        return self

    def _executer(self) -> None:
        try:
            resultat = self._fonction(self._signaler)
        except Exception as err:  # noqa: BLE001 - toute erreur doit revenir à l'interface
            self._emettre(self.echouee, err)
        else:
            self._emettre(self.reussie, resultat)

    def _signaler(self, valeur) -> None:
        self._emettre(self.progres, valeur)

    @staticmethod
    def _emettre(signal, valeur) -> None:
        try:
            signal.emit(valeur)
        except RuntimeError:
            pass  # la fenêtre a été fermée entre-temps

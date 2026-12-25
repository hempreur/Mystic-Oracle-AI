"""Bruits de cartes et ambiances sonores. L'application reste entièrement utilisable sans carte son."""

from __future__ import annotations

import logging
from datetime import date

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from ..chemins import RESSOURCES

EFFETS = ("melange", "pose", "retourne")
AMBIANCES = {"aucune": "Silence", "nuit": "Nuit étoilée", "harpe": "Harpe lente", "pluie": "Pluie douce", "feu": "Feu de bois"}
DECORS = {"auto": "Selon la saison", "aucun": "Aucun", "printemps": "Printemps", "ete": "Été", "automne": "Automne",
          "hiver": "Hiver", "etoiles": "Étoiles"}


def saison(jour: date) -> str:
    """Saison de l'hémisphère Nord."""
    repere = (jour.month, jour.day)
    return "hiver" if repere < (3, 20) or repere >= (12, 21) else "printemps" if repere < (6, 21) else \
        "ete" if repere < (9, 22) else "automne"


class Ambiance(QObject):
    decorChange = Signal()

    def __init__(self, donnees, parent=None):
        super().__init__(parent)
        self.donnees = donnees
        self._sons: dict = {}
        self._boucle, self._nom, self._en_veille = None, "aucune", False
        self._sortie = self._detecter()
        donnees.reglagesChange.connect(self._appliquer)
        self._appliquer()

    @staticmethod
    def _detecter() -> bool:
        try:
            from PySide6.QtMultimedia import QMediaDevices
            return bool(QMediaDevices.audioOutputs())
        except (ImportError, RuntimeError):
            logging.getLogger("mystic").warning("Module audio indisponible : les sons sont désactivés.")
            return False

    def _charger(self, nom: str):
        from PySide6.QtMultimedia import QSoundEffect
        if nom not in self._sons:
            son = QSoundEffect(self)
            son.setSource(QUrl.fromLocalFile(str(RESSOURCES / "sons" / f"{nom}.wav")))
            self._sons[nom] = son
        return self._sons[nom]

    def _appliquer(self) -> None:
        self.decorChange.emit()
        if not self._sortie:
            return
        voulue, volume = self.donnees.valeur("ambiance"), float(self.donnees.valeur("volume"))
        if voulue not in AMBIANCES or self._en_veille or volume <= 0:
            voulue = "aucune"
        if voulue != self._nom:
            if self._boucle:
                self._boucle.stop()
                self._sons.pop(self._nom, None)
                self._boucle.deleteLater()
                self._boucle = None
            self._nom = voulue
            if voulue != "aucune":
                self._boucle = self._charger(voulue)
                self._boucle.setLoopCount(-2)  # QSoundEffect.Infinite
                self._boucle.setVolume(volume * 0.6)
                self._boucle.play()
        elif self._boucle:
            self._boucle.setVolume(volume * 0.6)

    @Slot(str)
    def jouer(self, nom: str) -> None:
        if not self._sortie or nom not in EFFETS or not self.donnees.valeur("effets_sonores"):
            return
        son = self._charger(nom)
        son.setVolume(float(self.donnees.valeur("volume")))
        son.play()

    @Slot(bool)
    def veille(self, reduite: bool) -> None:
        """Le silence se fait quand la fenêtre est réduite."""
        self._en_veille = reduite
        self._appliquer()

    def _decor(self) -> str:
        choix = self.donnees.valeur("decor")
        return saison(date.today()) if choix == "auto" else choix if choix in DECORS else "aucun"

    decor = Property(str, _decor, notify=decorChange)
    sortieAudio = Property(bool, lambda self: self._sortie, constant=True)
    ambiances = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in AMBIANCES.items()], constant=True)
    decors = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in DECORS.items()], constant=True)

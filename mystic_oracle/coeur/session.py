"""Tirage des cartes : mélange, coupe, sélection.

Ce module ne reçoit ni la question ni le modèle d'IA : le hasard en est indépendant par construction.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from .cartes import JeuDeCartes
from .tirages import ErreurTirage

ORIENTATIONS = {
    "documentee": "Seulement les lames dont la règle est documentée",
    "toutes": "Toutes les lames (lecture personnalisée)",
    "aucune": "Toujours à l'endroit",
}
MAX_COMPLEMENTS = 7


@dataclass(frozen=True)
class CarteTiree:
    numero: int
    envers: bool
    position: int  # numéro d'emplacement ; 0 pour la carte thème
    nature: str = "principale"  # principale, theme, complementaire, recouvrement
    ordre: int = 0

    def en_dict(self) -> dict:
        return asdict(self)


class SessionTirage:
    def __init__(self, jeu: JeuDeCartes, methode: dict, orientation: str = "documentee",
                 carte_theme: int | None = None, hasard: random.Random | None = None):
        self.jeu, self.methode, self.orientation = jeu, methode, orientation
        self.hasard = hasard or random.SystemRandom()
        self.carte_theme = int(carte_theme) if carte_theme else None
        if self.carte_theme and self.carte_theme not in jeu.cartes:
            self.carte_theme = None
        besoin = len(methode["positions"]) + bool(self.carte_theme)
        if besoin > len(jeu):
            raise ErreurTirage(f"Ce jeu n'a que {len(jeu)} cartes ; ce tirage en demande {besoin}.")
        self.coupe = None
        self.remettre()

    def remettre(self) -> None:
        self.tirees: list[CarteTiree] = []
        if self.carte_theme:
            self.tirees.append(CarteTiree(self.carte_theme, False, 0, "theme", 0))
        self.melanger()

    def melanger(self) -> None:
        """Mélange de Fisher-Yates alimenté par le générateur cryptographique du système."""
        if any(c.nature != "theme" for c in self.tirees):
            raise ErreurTirage("Les cartes déjà tirées ne peuvent plus être mélangées.")
        self.paquet = [n for n in self.jeu.cartes if n != self.carte_theme]
        self.hasard.shuffle(self.paquet)
        self.sens = {n: self._envers(n) for n in self.paquet}
        self.coupe = None

    def couper(self, rang: int | None = None) -> int:
        if any(c.nature != "theme" for c in self.tirees):
            raise ErreurTirage("La coupe se fait avant de choisir les cartes.")
        if rang is None:
            rang = self.hasard.randrange(1, len(self.paquet))
        rang = max(1, min(len(self.paquet) - 1, int(rang)))
        self.paquet = self.paquet[rang:] + self.paquet[:rang]
        self.coupe = rang
        return rang

    def _envers(self, numero: int) -> bool:
        if self.orientation == "aucune":
            return False
        documentee = self.jeu.carte(numero)["orientation"]["regle_documentee"]
        if self.orientation == "documentee" and not documentee:
            return False
        return self.hasard.random() < 0.5

    @property
    def principales(self) -> list[CarteTiree]:
        return [c for c in self.tirees if c.nature == "principale"]

    @property
    def attendues(self) -> int:
        return len(self.methode["positions"])

    @property
    def complet(self) -> bool:
        return len(self.principales) == self.attendues

    @property
    def restantes(self) -> int:
        return len(self.paquet)

    def choisir(self, rang: int) -> CarteTiree:
        """Retire du paquet la carte face cachée située à ce rang."""
        if self.complet:
            raise ErreurTirage("Toutes les cartes du tirage sont déjà choisies.")
        if not 0 <= rang < len(self.paquet):
            raise ErreurTirage("Cette carte n'est plus dans le paquet.")
        numero = self.paquet.pop(rang)
        return self._ajouter(numero, self.sens[numero], len(self.principales) + 1, "principale")

    def completer(self) -> list[CarteTiree]:
        """Tirage automatique des cartes manquantes."""
        nouvelles = []
        while not self.complet:
            nouvelles.append(self.choisir(self.hasard.randrange(len(self.paquet))))
        return nouvelles

    def saisir(self, numero: int, envers: bool = False) -> CarteTiree:
        """Ajoute une carte provenant d'un jeu physique."""
        if self.complet:
            raise ErreurTirage("Toutes les cartes du tirage sont déjà saisies.")
        self._retirer(numero)
        return self._ajouter(int(numero), bool(envers), len(self.principales) + 1, "principale")

    def annuler_derniere(self) -> CarteTiree | None:
        """Corrige une saisie manuelle ; sans objet pour un tirage au hasard."""
        if not self.principales or len(self.tirees) != len(self.principales) + bool(self.carte_theme):
            return None
        carte = self.tirees.pop()
        self.paquet.append(carte.numero)
        return carte

    def ajouter_carte(self, position: int, nature: str = "complementaire",
                      numero: int | None = None, envers: bool = False) -> CarteTiree:
        """Tire une carte complémentaire ou de recouvrement parmi les cartes restantes."""
        if not self.complet:
            raise ErreurTirage("Terminez d'abord le tirage principal.")
        cle = {"complementaire": "complement", "recouvrement": "recouvrement"}[nature]
        if not self.methode.get(cle, True):
            raise ErreurTirage("Cette méthode ne prévoit pas cette possibilité.")
        if not 0 <= position <= self.attendues:
            raise ErreurTirage("Emplacement inconnu.")
        if nature == "recouvrement":
            if position == 0:
                raise ErreurTirage("Choisissez la carte à recouvrir.")
            if self.couches(position) >= self.methode.get("recouvrements", 1):
                raise ErreurTirage("Cette carte est déjà recouverte.")
        elif sum(c.nature == nature for c in self.tirees) >= MAX_COMPLEMENTS:
            raise ErreurTirage(f"Un tirage accepte {MAX_COMPLEMENTS} cartes complémentaires au maximum.")
        if not self.paquet:
            raise ErreurTirage("Il ne reste aucune carte.")
        if numero is None:
            numero = self.paquet.pop(self.hasard.randrange(len(self.paquet)))
            envers = self.sens[numero]
        else:
            self._retirer(numero)
        return self._ajouter(int(numero), bool(envers), position, nature)

    def couches(self, position: int) -> int:
        return sum(c.nature == "recouvrement" and c.position == position for c in self.tirees)

    def recouvrir_tout(self) -> list[CarteTiree]:
        """Pose une couche complète, une carte sur chaque emplacement le moins recouvert."""
        niveau = min(self.couches(p) for p in range(1, self.attendues + 1))
        cibles = [p for p in range(1, self.attendues + 1) if self.couches(p) == niveau]
        if len(cibles) > len(self.paquet):
            raise ErreurTirage("Il ne reste pas assez de cartes pour tout recouvrir.")
        return [self.ajouter_carte(p, "recouvrement") for p in cibles]

    def _retirer(self, numero: int) -> None:
        if int(numero) not in self.jeu.cartes:
            raise ErreurTirage("Cette carte n'existe pas dans le jeu.")
        try:
            self.paquet.remove(int(numero))
        except ValueError as err:
            raise ErreurTirage("Cette carte est déjà présente dans le tirage.") from err

    def _ajouter(self, numero: int, envers: bool, position: int, nature: str) -> CarteTiree:
        carte = CarteTiree(numero, envers, position, nature, len(self.tirees) + 1)
        self.tirees.append(carte)
        return carte

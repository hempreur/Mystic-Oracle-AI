"""Méthodes de tirage : définitions, méthodes personnelles et calculs du nombre de cartes."""

from __future__ import annotations

import copy
import re
import unicodedata
from datetime import date
from pathlib import Path

from ..chemins import DONNEES, ecrire_json, lire_json

ROLES = {
    "situation": "Situation", "passe": "Passé / origine", "futur": "Futur / tendance",
    "evolution": "Évolution", "favorable": "Élément favorable", "obstacle": "Obstacle",
    "conseil": "Conseil", "synthese": "Conclusion", "dominante": "Élément dominant",
    "soi": "Vous-même", "autre": "L'autre personne", "indice": "Indice oui / non",
    "trait": "Trait de caractère", "ligne": "Lecture d'ensemble", "libre": "Sans rôle imposé",
    "option_a": "Option A : atouts", "option_a_limite": "Option A : limites",
    "option_b": "Option B : atouts", "option_b_limite": "Option B : limites",
}
CATEGORIES = {
    "rapide": "Tirages rapides", "traditionnel": "Tirages traditionnels",
    "approfondi": "Tirages approfondis", "thematique": "Tirages thématiques",
    "personnel": "Mes méthodes",
}
STATUTS = {
    "documentee": "Méthode documentée",
    "variante": "Méthode documentée, adaptée",
    "personnalisee": "Méthode personnalisée",
}
MAX_CARTES = 30


class ErreurTirage(ValueError):
    pass


def _lettres(texte: str) -> str:
    sans_accents = unicodedata.normalize("NFD", texte.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae"))
    return re.sub(r"[^A-Z]", "", sans_accents.upper())


def reduire(nombre: int) -> int:
    """Réduction entre 1 et 9 ; 11 et 22 sont conservés comme nombres maîtres."""
    while nombre > 9 and nombre not in (11, 22):
        nombre = sum(int(c) for c in str(nombre))
    return nombre


def chemin_de_vie(texte: str) -> int:
    trouve = re.fullmatch(r"\s*(\d{1,2})[/.\- ](\d{1,2})[/.\- ](\d{4})\s*", texte)
    try:
        jour, mois, annee = map(int, trouve.groups())
        naissance = date(annee, mois, jour)
    except (AttributeError, ValueError) as err:
        raise ErreurTirage("Indiquez la date de naissance au format JJ/MM/AAAA.") from err
    if naissance > date.today():
        raise ErreurTirage("La date de naissance est dans le futur.")
    return reduire(sum(int(c) for c in f"{jour:02d}{mois:02d}{annee}"))


def chiffre_cosmique(nom: str) -> int:
    lettres = _lettres(nom)
    if len(lettres) < 2:
        raise ErreurTirage("Indiquez le prénom et le nom.")
    return reduire(sum((ord(c) - 65) % 9 + 1 for c in lettres))


def _en_rangees(titres: list[str], role: str) -> list[dict]:
    """Dispose un nombre variable de cartes en rangées centrées."""
    total = len(titres)
    par_rangee = total if total <= 7 else (total + 1) // 2 if total <= 14 else (total + 2) // 3
    positions = []
    for i, titre in enumerate(titres):
        rangee, colonne = divmod(i, par_rangee)
        largeur = min(par_rangee, total - rangee * par_rangee)
        positions.append({"n": i + 1, "titre": titre, "role": role, "description": "",
                          "x": colonne - (largeur - 1) / 2, "y": rangee})
    return positions


def preparer(methode: dict, parametre: str = "") -> dict:
    """Renvoie la méthode avec ses emplacements définitifs."""
    methode = copy.deepcopy(methode)
    variable = methode.get("variable")
    if not variable:
        return methode
    if variable == "prenom":
        lettres = _lettres(parametre)
        if not 2 <= len(lettres) <= 20:
            raise ErreurTirage("Indiquez un prénom de 2 à 20 lettres.")
        methode["positions"] = _en_rangees([f"Lettre {c}" for c in lettres], "trait")
        # Règle de la source S13 : deux recouvrements pour un prénom de moins de sept lettres, un seul sinon.
        methode["recouvrements"] = 2 if len(lettres) < 7 else 1
        methode["calcul"] = (f"{len(lettres)} lettres : {len(lettres)} cartes, à recouvrir "
                             f"{'deux fois' if len(lettres) < 7 else 'une fois'}.")
        return methode
    if variable == "libre":
        try:
            nombre = int(parametre)
        except (TypeError, ValueError) as err:
            raise ErreurTirage("Indiquez le nombre de cartes.") from err
        if not 1 <= nombre <= MAX_CARTES:
            raise ErreurTirage(f"Choisissez entre 1 et {MAX_CARTES} cartes.")
        methode["calcul"] = f"{nombre} carte(s) choisies librement."
    elif variable == "chemin_de_vie":
        nombre = chemin_de_vie(parametre)
        methode["calcul"] = f"Chemin de vie {nombre} : {nombre} carte(s)."
    else:
        nombre = chiffre_cosmique(parametre)
        methode["calcul"] = f"Chiffre cosmique {nombre} : {nombre} carte(s)."
    methode["positions"] = _en_rangees([f"Carte {i + 1}" for i in range(nombre)], "libre")
    return methode


def nommer(methode: dict, premier: str, second: str) -> dict:
    """Remplace {A} et {B} par les noms des deux personnes concernées."""
    for p in methode["positions"]:
        p["titre"] = p["titre"].replace("{A}", premier or "Vous").replace("{B}", second or "L'autre personne")
    return methode


def valider_methode(methode: dict) -> dict:
    nom = str(methode.get("nom", "")).strip()
    if not nom:
        raise ErreurTirage("Donnez un nom à la méthode.")
    positions = methode.get("positions") or []
    if not 1 <= len(positions) <= MAX_CARTES:
        raise ErreurTirage(f"Une méthode comporte de 1 à {MAX_CARTES} emplacements.")
    propres = []
    for i, p in enumerate(positions):
        if p.get("role") not in ROLES:
            raise ErreurTirage(f"Rôle inconnu à l'emplacement {i + 1}.")
        titre = str(p.get("titre", "")).strip() or f"Emplacement {i + 1}"
        propres.append({"n": i + 1, "titre": titre[:60], "role": p["role"],
                        "description": str(p.get("description", ""))[:300],
                        "x": float(p["x"]), "y": float(p["y"])})
    identifiant = methode.get("id") or "perso_" + (_lettres(nom).lower()[:24] or "methode")
    return {
        "id": identifiant, "nom": nom[:60], "categorie": "personnel", "statut": "personnalisee",
        "sources": [], "description": str(methode.get("description", "")).strip(),
        "regle": str(methode.get("regle", "")).strip() or "Chaque carte se lit selon son emplacement.",
        "domaine": methode.get("domaine") or None, "carte_theme": False, "variable": None,
        "recouvrement": True, "complement": True, "positions": propres,
    }


class CatalogueTirages:
    def __init__(self, utilisateur: Path):
        self.fichier = Path(utilisateur) / "tirages_perso.json"
        self.livres = {t["id"]: t for t in lire_json(DONNEES / "tirages.json")["tirages"]}
        perso = lire_json(self.fichier)["tirages"] if self.fichier.exists() else []
        self.perso = {t["id"]: valider_methode(t) for t in perso}

    def tous(self) -> list[dict]:
        return [*self.livres.values(), *self.perso.values()]

    def obtenir(self, identifiant: str) -> dict:
        return self.livres.get(identifiant) or self.perso[identifiant]

    def enregistrer(self, methode: dict) -> dict:
        nouvelle = valider_methode(methode)
        if nouvelle["id"] in self.livres:
            raise ErreurTirage("Les méthodes livrées ne peuvent pas être remplacées.")
        if not methode.get("id"):
            base, n = nouvelle["id"], 2
            while nouvelle["id"] in self.perso:
                nouvelle["id"] = f"{base}_{n}"
                n += 1
        self.perso[nouvelle["id"]] = nouvelle
        self._sauver()
        return nouvelle

    def supprimer(self, identifiant: str) -> None:
        if identifiant in self.livres:
            raise ErreurTirage("Les méthodes livrées ne peuvent pas être supprimées.")
        self.perso.pop(identifiant, None)
        self._sauver()

    def _sauver(self) -> None:
        ecrire_json(self.fichier, {"format": 1, "tirages": list(self.perso.values())})

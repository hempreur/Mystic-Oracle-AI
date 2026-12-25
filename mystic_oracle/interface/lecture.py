"""Transforme le texte d'une lecture en blocs affichables, y compris pendant la génération."""

from __future__ import annotations

import html
import re

from PySide6.QtCore import QAbstractListModel, QByteArray, QModelIndex, Qt

from ..coeur.contexte import normaliser
from ..coeur.regles import TITRES

_TITRES = {normaliser(v): v for v in TITRES.values()}
_CLES = {normaliser(v): k for k, v in TITRES.items()}


def en_ligne(texte: str) -> str:
    texte = html.escape(texte, quote=False)
    texte = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texte)
    texte = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", texte)
    return texte.replace("**", "").strip()


def riche(texte: str) -> str:
    lignes = []
    for ligne in texte.strip().split("\n"):
        if not ligne.strip():
            continue
        puce = re.match(r"\s*(?:[-•*]|\d+[.)])\s+(.*)", ligne)
        lignes.append(f"•&nbsp;&nbsp;{en_ligne(puce[1])}" if puce else en_ligne(re.sub(r"^#+\s*", "", ligne)))
    return "<br>".join(lignes)


def uniformiser(texte: str) -> str:
    """Certains modèles écrivent « **Synthèse finale** » au lieu de « ## Synthèse finale », ou ajoutent des filets."""
    lignes = []
    for ligne in texte.split("\n"):
        if re.fullmatch(r"\s*([-*_])(\s*\1){2,}\s*", ligne):
            continue
        nu = ligne.strip().strip("#*_: ")
        if ligne.strip()[:1] in ("#", "*", "_"):
            # « ## Réponse à votre question, Camille » reste la rubrique « Réponse à votre question ».
            connu = next((t for cle, t in _TITRES.items() if re.fullmatch(rf"{re.escape(cle)}(\s*[,:(].{{0,60}})?", normaliser(nu))), None)
            if connu and (len(nu) == len(connu) or ligne.strip().startswith("#")):
                ligne = f"## {connu}"
        lignes.append(ligne)
    return "\n".join(lignes)


def decouper(texte: str, cartes: list[dict]) -> list[dict]:
    """Une ligne par rubrique, et une ligne par carte dans l'analyse individuelle."""
    blocs, titre, corps = [], None, []

    def clore():
        if titre is None and not "".join(corps).strip():
            return
        blocs.append((titre or TITRES["reponse"], "\n".join(corps)))

    for ligne in uniformiser(texte).split("\n"):
        trouve = re.match(r"\s*#{1,4}\s+(.+?)\s*#*\s*$", ligne)
        if trouve:
            clore()
            titre, corps = trouve[1].strip("* :"), []
        else:
            corps.append(ligne)
    clore()
    cles = [_CLES.get(normaliser(t), "autre") for t, _ in blocs]
    cote_a_cote = "favorables" in cles and "vigilance" in cles
    lignes = []
    for (nom, contenu), cle in zip(blocs, cles):
        base = {"cle": cle, "titre": nom, "texte": "", "numero": 0, "demi": cote_a_cote and cle in ("favorables", "vigilance")}
        if cle != "cartes":
            lignes.append({**base, "texte": riche(contenu)})
            continue
        lignes.append(base)
        restantes = {c["numero"]: c for c in cartes}
        # Une carte par puce, ou par paragraphe commençant par un nom en gras ou en italique.
        for bloc in re.split(r"\n(?=\s*(?:(?:[-•*]|\d+[.)])\s|\*{1,2}\S))", "\n" + contenu.strip("\n")):
            propre = re.sub(r"^\s*(?:[-•*]|\d+[.)])\s+", "", bloc.strip())
            if not propre:
                continue
            debut = normaliser(propre[:140])
            candidates = [c for c in restantes.values() if normaliser(c["nom"]) in debut]
            carte = max(candidates, key=lambda c: len(c["nom"]), default=None)
            numero = 0
            if carte:
                numero = carte["numero"]
                restantes.pop(numero)
            lignes.append({**base, "cle": "carte", "titre": "", "texte": riche(propre), "numero": numero})
    return lignes


class ModeleLecture(QAbstractListModel):
    """Modèle stable : pendant la génération, seules les lignes modifiées sont redessinées."""

    ROLES = {Qt.ItemDataRole.UserRole + i: nom for i, nom in enumerate(("cle", "titre", "texte", "numero", "demi"), 1)}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lignes: list[dict] = []

    def roleNames(self):
        return {role: QByteArray(nom.encode()) for role, nom in self.ROLES.items()}

    def rowCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(self.lignes)

    def data(self, index, role):
        if not index.isValid() or role not in self.ROLES:
            return None
        return self.lignes[index.row()][self.ROLES[role]]

    def remplacer(self, lignes: list[dict]) -> None:
        commun = min(len(lignes), len(self.lignes))
        for i in range(commun):
            if self.lignes[i] != lignes[i]:
                self.lignes[i] = lignes[i]
                self.dataChanged.emit(self.index(i), self.index(i))
        if len(lignes) > commun:
            self.beginInsertRows(QModelIndex(), commun, len(lignes) - 1)
            self.lignes.extend(lignes[commun:])
            self.endInsertRows()
        elif len(self.lignes) > commun:
            self.beginRemoveRows(QModelIndex(), commun, len(self.lignes) - 1)
            del self.lignes[commun:]
            self.endRemoveRows()

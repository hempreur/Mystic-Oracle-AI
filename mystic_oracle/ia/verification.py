"""Contrôle des textes générés : aucune carte absente du tirage ne doit y figurer."""

from __future__ import annotations

import re

from ..coeur.cartes import JeuDeCartes

_CERTITUDES = re.compile(
    r"(il est (certain|garanti)|je vous (garantis|assure) que|sans aucun doute, vous (allez|aurez)|"
    r"vous êtes enceinte|vous allez mourir|vous souffrez d['e])", re.I)
_PHRASE = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÀ-ÖØ-Þ*«L])")


def _motif(nom: str) -> re.Pattern:
    """Reconnaît « La Rose », « de la Rose » ou « **La Rose** », mais pas « la rose » ni « l'argent »."""
    nom = nom.replace("’", "'")
    article, _, reste = nom.partition(" ") if not nom.startswith("L'") else ("L'", "", nom[2:])
    if not reste:
        article, reste = "", nom
    corps = re.escape(reste).replace("'", "['’]").replace(r"\ ", r"\s+")
    avant = {"L'": r"[Ll]['’]", "Le": r"(?:[Ll]e|[Dd]u|[Aa]u)\s+", "La": r"[Ll]a\s+",
             "Les": r"(?:[Ll]es|[Dd]es|[Aa]ux)\s+"}.get(article, r"\b")
    return re.compile(rf"(?<!\w){avant}\**{corps}(?!\w)")


def cartes_absentes(texte: str, jeu: JeuDeCartes, presentes: set[int]) -> dict[int, re.Pattern]:
    autorises = " | ".join(jeu.carte(n)["nom"] for n in presentes)
    trouvees = {}
    for numero, carte in jeu.cartes.items():
        if numero in presentes:
            continue
        motif = _motif(carte["nom"])
        # « L'Homme » est contenu dans « L'Homme Âgé » : on retire d'abord les noms autorisés.
        if motif.search(autorises):
            propre = re.sub("|".join(re.escape(jeu.carte(n)["nom"]) for n in presentes), "", texte)
        else:
            propre = texte
        if motif.search(propre):
            trouvees[numero] = motif
    return trouvees


def corriger(texte: str, jeu: JeuDeCartes, presentes: set[int]) -> tuple[str, list[str]]:
    """Retire les phrases qui citent une carte absente et signale chaque correction."""
    alertes = []
    absentes = cartes_absentes(texte, jeu, presentes)
    if absentes:
        lignes = []
        for ligne in texte.split("\n"):
            if ligne.startswith("## ") or not any(m.search(ligne) for m in absentes.values()):
                lignes.append(ligne)
                continue
            gardees = [p for p in _PHRASE.split(ligne) if not any(m.search(p) for m in absentes.values())]
            if gardees and " ".join(gardees).strip(" -*"):
                lignes.append(" ".join(gardees))
        texte = "\n".join(lignes)
        noms = ", ".join(jeu.carte(n)["nom"] for n in absentes)
        alertes.append(f"L'IA avait cité une carte absente du tirage ({noms}) : le passage a été retiré.")
    if _CERTITUDES.search(texte):
        alertes.append("Un passage est formulé de façon trop affirmative : lisez-le comme une possibilité.")
    return texte.strip(), alertes

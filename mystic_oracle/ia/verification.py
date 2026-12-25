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
    trouvees = {}
    for numero, carte in jeu.cartes.items():
        if numero in presentes:
            continue
        motif, propre = _motif(carte["nom"]), texte
        # « L'Homme » est contenu dans « L'Homme Âgé » : on retire d'abord les cartes tirées dont le nom englobe celui-ci.
        for nom in (jeu.carte(n)["nom"] for n in presentes):
            if motif.search(nom):
                propre = re.sub(_motif(nom).pattern, "", propre, flags=re.I)
        if motif.search(propre):
            trouvees[numero] = motif
    return trouvees


def adresser(texte: str, nom: str) -> str:
    """S'assure que la réponse s'adresse bien à la personne, même si le modèle a oublié de la nommer."""
    if not nom or nom.lower() in texte.lower():
        return texte
    lignes = texte.split("\n")
    for i, ligne in enumerate(lignes):
        if ligne[:1].isalpha():
            debut = ligne if ligne[:2].isupper() else ligne[0].lower() + ligne[1:]
            lignes[i] = f"{nom}, {debut}"
            break
    return "\n".join(lignes)


_RETOUR = re.compile(r"\b(revien\w*|reven\w*|réappar\w*|de retour|insist\w*|de nouveau|à nouveau|encore présent\w*|reste présent\w*)\b", re.I)


def verifier_retours(texte: str, jeu: JeuDeCartes, communes: set[int]) -> tuple[str, list[str]]:
    """Dans la comparaison de deux tirages, retire les phrases qui font revenir une carte qui ne revient pas."""
    faux = cartes_absentes(texte, jeu, communes)
    lignes, retirees = [], 0
    for ligne in texte.split("\n"):
        if ligne.startswith("## ") or not _RETOUR.search(ligne):
            lignes.append(ligne)
            continue
        phrases = _PHRASE.split(ligne)
        gardees = [p for p in phrases if not (_RETOUR.search(p) and any(m.search(p) for m in faux.values()))]
        retirees += len(phrases) - len(gardees)
        if " ".join(gardees).strip(" -*"):
            lignes.append(" ".join(gardees))
    alerte = "L'IA avait présenté comme récurrente une carte qui ne l'est pas : le passage a été retiré."
    return "\n".join(lignes), [alerte] if retirees else []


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

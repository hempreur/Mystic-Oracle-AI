"""Chargement, personnalisation, importation et exportation des jeux de cartes."""

from __future__ import annotations

import copy
import json
import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

from ..chemins import DONNEES, ecrire_json, lire_json

DOMAINES = {
    "general": "Général",
    "sentiments": "Sentiments",
    "travail": "Travail",
    "finances": "Finances",
    "famille": "Famille",
    "relations": "Relations",
    "spirituel": "Spirituel",
}
IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
TAILLE_MAX = 300 * 1024 * 1024
# Champs que l'utilisateur peut réécrire depuis la bibliothèque.
CHAMPS_MODIFIABLES = {
    "symbolique", "conseil", "temporel", "mots_cles", "polarite",
    *(f"significations.{c}" for c in ("positif", "defavorable", "neutre")),
    *(f"interpretations.{d}" for d in DOMAINES),
}


class ErreurJeu(ValueError):
    """Jeu de cartes illisible ou incomplet."""


def _completer(carte: dict) -> dict:
    """Donne une valeur vide aux champs facultatifs : une donnée absente reste signalée."""
    carte.setdefault("id", f"carte-{int(carte['numero']):02d}")
    carte.setdefault("categorie", "autres")
    carte.setdefault("illustration", "")
    carte.setdefault("polarite", 0)
    carte.setdefault("mots_cles", [])
    for champ in ("symbolique", "conseil", "note_documentaire"):
        carte.setdefault(champ, "")
    carte.setdefault("temporel", None)
    carte.setdefault("sources", [])
    significations = carte.setdefault("significations", {})
    for cle in ("positif", "defavorable", "neutre"):
        significations.setdefault(cle, "")
    interpretations = carte.setdefault("interpretations", {})
    for cle in DOMAINES:
        interpretations.setdefault(cle, "")
    carte.setdefault("orientation", {"regle_documentee": False, "polarite_envers": None, "envers": None})
    return carte


def valider_jeu(jeu: dict) -> dict:
    if not isinstance(jeu, dict) or not isinstance(jeu.get("cartes"), list) or not jeu["cartes"]:
        raise ErreurJeu("Le fichier deck.json ne contient aucune carte.")
    if not re.fullmatch(r"[a-z0-9_-]{1,40}", str(jeu.get("id", ""))):
        raise ErreurJeu("L'identifiant du jeu doit contenir uniquement a-z, 0-9, - et _.")
    vus: set[int] = set()
    for carte in jeu["cartes"]:
        if not isinstance(carte, dict) or not str(carte.get("nom", "")).strip():
            raise ErreurJeu("Une carte n'a pas de nom.")
        try:
            carte["numero"] = int(carte["numero"])
            carte["polarite"] = max(-2, min(2, int(carte.get("polarite", 0))))
        except (KeyError, TypeError, ValueError) as err:
            raise ErreurJeu(f"Numéro ou polarité invalide : {carte.get('nom')}.") from err
        if carte["numero"] in vus:
            raise ErreurJeu(f"Le numéro {carte['numero']} apparaît deux fois.")
        vus.add(carte["numero"])
        _completer(carte)
    jeu.setdefault("nom", jeu["id"])
    jeu.setdefault("categories", {})
    jeu.setdefault("dos", "")
    return jeu


class JeuDeCartes:
    def __init__(self, dossier: Path, surcharges: dict | None = None, integre: bool = False):
        self.dossier = Path(dossier)
        self.integre = integre
        jeu = valider_jeu(lire_json(self.dossier / "deck.json"))
        self.id, self.nom = jeu["id"], jeu["nom"]
        self.infos = {k: v for k, v in jeu.items() if k != "cartes"}
        self.categories = jeu["categories"]
        self.originales = {c["numero"]: c for c in jeu["cartes"]}
        fichier = self.dossier / "associations.json"
        brut = lire_json(fichier) if fichier.exists() else {}
        self.modificateurs = {m["carte"]: m for m in brut.get("modificateurs", [])}
        self.saisons = brut.get("saisons", {"cartes": [], "regle": ""})
        self.cartes_theme = brut.get("cartes_theme", {})
        self.paires_livrees = brut.get("paires", [])
        self.appliquer(surcharges or {})

    def appliquer(self, surcharges: dict) -> None:
        """Superpose les textes personnels sans jamais toucher aux données d'origine."""
        self.cartes = copy.deepcopy(self.originales)
        for numero, champs in surcharges.get("cartes", {}).items():
            carte = self.cartes.get(int(numero))
            if carte is None:
                continue
            for champ, valeur in champs.items():
                if champ not in CHAMPS_MODIFIABLES:
                    continue
                cible, _, sous = champ.partition(".")
                if sous:
                    carte[cible][sous] = valeur
                else:
                    carte[cible] = valeur
            carte["personnalisee"] = sorted(champs)
        self.paires = {}
        for paire in [*self.paires_livrees, *surcharges.get("associations", [])]:
            self.paires[frozenset(paire["cartes"])] = paire

    def __len__(self) -> int:
        return len(self.cartes)

    def carte(self, numero: int) -> dict:
        return self.cartes[int(numero)]

    def image(self, numero: int) -> Path | None:
        return self._fichier(self.carte(numero)["illustration"])

    def dos(self) -> Path | None:
        return self._fichier(self.infos.get("dos", ""))

    def _fichier(self, relatif: str) -> Path | None:
        if not relatif:
            return None
        chemin = (self.dossier / relatif).resolve()
        if self.dossier.resolve() in chemin.parents and chemin.is_file():
            return chemin
        return None

    def associations_de(self, numero: int) -> list[dict]:
        return [p for cle, p in self.paires.items() if int(numero) in cle]


class Bibliotheque:
    """Jeu intégré, jeux importés et personnalisations de l'utilisateur."""

    def __init__(self, utilisateur: Path):
        self.dossier = Path(utilisateur) / "jeux"
        self.fichier_perso = Path(utilisateur) / "personnalisation.json"
        self.perso = lire_json(self.fichier_perso) if self.fichier_perso.exists() else {}
        self.jeux: dict[str, JeuDeCartes] = {}
        self.erreurs: list[str] = []
        self.recharger()

    def recharger(self) -> None:
        self.jeux.clear()
        self.erreurs.clear()
        integre = JeuDeCartes(DONNEES / "decks" / "oracle61", self.perso.get("oracle61"), integre=True)
        self.jeux[integre.id] = integre
        if not self.dossier.exists():
            return
        for dossier in sorted(self.dossier.iterdir()):
            if (dossier / "deck.json").exists():
                try:
                    jeu = JeuDeCartes(dossier, self.perso.get(dossier.name))
                    self.jeux[jeu.id] = jeu
                except (ValueError, KeyError, OSError) as err:
                    self.erreurs.append(f"{dossier.name} : {err}")

    def modifier(self, jeu: str, numero: int, champ: str, valeur) -> None:
        if champ not in CHAMPS_MODIFIABLES:
            raise ErreurJeu(f"Champ non modifiable : {champ}")
        cartes = self.perso.setdefault(jeu, {}).setdefault("cartes", {})
        cartes.setdefault(str(numero), {})[champ] = valeur
        self._sauver(jeu)

    def retablir(self, jeu: str, numero: int) -> None:
        self.perso.get(jeu, {}).get("cartes", {}).pop(str(numero), None)
        self._sauver(jeu)

    def _sauver(self, jeu: str) -> None:
        ecrire_json(self.fichier_perso, self.perso)
        self.jeux[jeu].appliquer(self.perso.get(jeu, {}))

    def exporter(self, jeu_id: str, destination: Path) -> None:
        jeu = self.jeux[jeu_id]
        contenu = {**jeu.infos, "cartes": [
            {k: v for k, v in c.items() if k != "personnalisee"} for c in jeu.cartes.values()]}
        associations = {
            "paires": list(jeu.paires.values()), "modificateurs": list(jeu.modificateurs.values()),
            "saisons": jeu.saisons, "cartes_theme": jeu.cartes_theme}
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("deck.json", json.dumps(contenu, ensure_ascii=False, indent=1))
            archive.writestr("associations.json", json.dumps(associations, ensure_ascii=False, indent=1))
            for relatif in {c["illustration"] for c in jeu.cartes.values()} | {jeu.infos.get("dos", "")}:
                fichier = jeu._fichier(relatif)
                if fichier:
                    archive.write(fichier, relatif)

    def importer(self, source: Path) -> str:
        """Importe une archive .zip contenant deck.json et ses images."""
        try:
            archive = zipfile.ZipFile(source)
        except (zipfile.BadZipFile, OSError) as err:
            raise ErreurJeu("Ce fichier n'est pas une archive .zip lisible.") from err
        with archive:
            entrees = [i for i in archive.infolist() if not i.is_dir()]
            if sum(i.file_size for i in entrees) > TAILLE_MAX:
                raise ErreurJeu("L'archive dépasse 300 Mo.")
            noms = {i.filename for i in entrees}
            if "deck.json" not in noms:
                raise ErreurJeu("L'archive doit contenir un fichier deck.json à sa racine.")
            try:
                jeu = valider_jeu(json.loads(archive.read("deck.json").decode("utf-8-sig")))
            except (UnicodeDecodeError, json.JSONDecodeError) as err:
                raise ErreurJeu(f"deck.json est illisible : {err}") from err
            if jeu["id"] == "oracle61":
                jeu["id"] = "oracle61-import"
                jeu["nom"] = f"{jeu['nom']} (importé)"
            cible = self.dossier / jeu["id"]
            temporaire = self.dossier / f".import-{jeu['id']}"
            shutil.rmtree(temporaire, ignore_errors=True)
            temporaire.mkdir(parents=True)
            try:
                for entree in entrees:
                    chemin = PurePosixPath(entree.filename.replace("\\", "/"))
                    if chemin.is_absolute() or ".." in chemin.parts or ":" in entree.filename:
                        raise ErreurJeu("L'archive contient un chemin interdit.")
                    if chemin.suffix.lower() not in IMAGES and str(chemin) != "associations.json":
                        continue
                    sortie = temporaire / chemin
                    sortie.parent.mkdir(parents=True, exist_ok=True)
                    sortie.write_bytes(archive.read(entree))
                ecrire_json(temporaire / "deck.json", jeu)
                JeuDeCartes(temporaire)  # vérifie que le résultat se charge
                shutil.rmtree(cible, ignore_errors=True)
                temporaire.rename(cible)
            except (KeyError, TypeError, AttributeError, json.JSONDecodeError) as err:
                raise ErreurJeu(f"Contenu du jeu invalide : {err}") from err
            finally:
                shutil.rmtree(temporaire, ignore_errors=True)
        self.recharger()
        return jeu["id"]

    def supprimer(self, jeu_id: str) -> None:
        jeu = self.jeux.get(jeu_id)
        if jeu is None or jeu.integre:
            raise ErreurJeu("Le jeu intégré ne peut pas être supprimé.")
        shutil.rmtree(jeu.dossier)
        self.recharger()

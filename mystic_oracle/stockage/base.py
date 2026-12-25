"""Base SQLite locale : consultations, journal, notes de cartes et réglages."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

VERSION = 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS consultations (
    id INTEGER PRIMARY KEY, cree_le TEXT NOT NULL, question TEXT NOT NULL, domaine TEXT NOT NULL,
    methode_id TEXT NOT NULL, methode_nom TEXT NOT NULL, jeu TEXT NOT NULL, mode TEXT NOT NULL,
    methode TEXT NOT NULL, tirees TEXT NOT NULL, analyse TEXT NOT NULL, interpretation TEXT NOT NULL,
    niveau TEXT NOT NULL, moteur TEXT NOT NULL, echanges TEXT NOT NULL, notes TEXT NOT NULL,
    favori INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_consultations_date ON consultations(cree_le);
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY, cree_le TEXT NOT NULL, modifie_le TEXT NOT NULL, titre TEXT NOT NULL,
    texte TEXT NOT NULL, humeur TEXT NOT NULL DEFAULT '',
    consultation INTEGER REFERENCES consultations(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS notes_cartes (
    jeu TEXT NOT NULL, numero INTEGER NOT NULL, texte TEXT NOT NULL, PRIMARY KEY (jeu, numero));
CREATE TABLE IF NOT EXISTS personnes (
    id INTEGER PRIMARY KEY, nom TEXT NOT NULL, naissance TEXT NOT NULL, pays TEXT NOT NULL, cree_le TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cartes_du_jour (
    jour TEXT NOT NULL, personne INTEGER NOT NULL, jeu TEXT NOT NULL, numero INTEGER NOT NULL, envers INTEGER NOT NULL,
    note TEXT NOT NULL DEFAULT '', PRIMARY KEY (jour, personne));
CREATE TABLE IF NOT EXISTS reglages (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
"""
REGLAGES = {
    "animations": True, "historique": True, "transparence": 0.86, "jeu": "oracle61", "niveau": "standard",
    "orientation": "documentee", "utiliser_ia": True, "modele": "", "materiel": "auto", "port_ollama": 11434,
    "temperature": 0.7, "contexte": 8192, "conserver_modele": "5m", "accueil_vu": False, "taille_texte": 1.0, "personne": 0, "style": "equilibre",
    "effets_sonores": True, "ambiance": "aucune", "volume": 0.5, "decor": "auto", "rappel": False, "heure_rappel": "08:30",
}
_JSON = ("methode", "tirees", "analyse", "echanges")
_MODIFIABLES = {"interpretation", "niveau", "moteur", "notes", "favori", "tirees", "analyse", "echanges"}


def maintenant() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _echapper(recherche: str) -> str:
    propre = recherche.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{propre}%"


class Base:
    def __init__(self, chemin: Path):
        self.chemin = Path(chemin)
        self.cx = sqlite3.connect(self.chemin)
        self.cx.row_factory = sqlite3.Row
        # Journal séparé : l'enregistrement n'attend plus le disque, l'interface ne se fige pas quand l'IA sature l'ordinateur.
        self.cx.execute("PRAGMA journal_mode = WAL")
        self.cx.execute("PRAGMA synchronous = NORMAL")
        version = self.cx.execute("PRAGMA user_version").fetchone()[0]
        if version > VERSION:
            self.cx.close()
            raise RuntimeError("Ces données proviennent d'une version plus récente de Mystic Oracle AI.")
        # Les données supprimées sont réécrites avec des zéros au lieu de rester lisibles dans le fichier.
        self.cx.execute("PRAGMA secure_delete = ON")
        self.cx.execute("PRAGMA foreign_keys = ON")
        self.cx.executescript(SCHEMA)
        self._ajouter_colonne("personnes", "fiche", "TEXT NOT NULL DEFAULT '{}'")
        self._ajouter_colonne("consultations", "suite_de", "INTEGER")
        if self._ajouter_colonne("consultations", "personne_id", "INTEGER"):
            # Rattache les consultations de la version 1.1 aux profils encore présents.
            self.cx.execute("UPDATE consultations SET personne_id = json_extract(analyse, '$.personne.id') "
                            "WHERE json_extract(analyse, '$.personne.id') IN (SELECT id FROM personnes)")
        self.cx.execute(f"PRAGMA user_version = {VERSION}")
        self.cx.commit()

    def _ajouter_colonne(self, table: str, nom: str, genre: str) -> bool:
        if nom in {x["name"] for x in self.cx.execute(f"PRAGMA table_info({table})")}:
            return False
        self.cx.execute(f"ALTER TABLE {table} ADD COLUMN {nom} {genre}")
        return True

    def _effacer_traces(self) -> None:
        """Après une suppression : compacte la base et vide le journal, où l'ancien texte resterait lisible."""
        self.cx.execute("VACUUM")
        self.cx.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()

    def fermer(self) -> None:
        self.cx.close()

    # Consultations
    def ajouter(self, c: dict) -> int:
        valeurs = {"cree_le": maintenant(), "interpretation": "", "notes": "", "echanges": [], "moteur": "",
                   "favori": 0, "personne_id": None, "suite_de": None, **c}
        for champ in _JSON:
            valeurs[champ] = json.dumps(valeurs[champ], ensure_ascii=False)
        colonnes = ("cree_le", "question", "domaine", "methode_id", "methode_nom", "jeu", "mode", "methode", "tirees",
                    "analyse", "interpretation", "niveau", "moteur", "echanges", "notes", "favori", "personne_id", "suite_de")
        with self.cx:
            curseur = self.cx.execute(
                f"INSERT INTO consultations ({','.join(colonnes)}) VALUES ({','.join('?' * len(colonnes))})",
                [valeurs[k] for k in colonnes])
        return curseur.lastrowid

    def modifier(self, identifiant: int, **champs) -> None:
        if inconnus := set(champs) - _MODIFIABLES:
            raise ValueError(f"Champs inconnus : {inconnus}")
        valeurs = [json.dumps(v, ensure_ascii=False) if k in _JSON else v for k, v in champs.items()]
        with self.cx:
            self.cx.execute(f"UPDATE consultations SET {', '.join(f'{k} = ?' for k in champs)} WHERE id = ?",
                            [*valeurs, identifiant])

    def lire(self, identifiant: int) -> dict | None:
        ligne = self.cx.execute("SELECT * FROM consultations WHERE id = ?", (identifiant,)).fetchone()
        if ligne is None:
            return None
        resultat = dict(ligne)
        for champ in _JSON:
            resultat[champ] = json.loads(resultat[champ])
        return resultat

    def lister(self, recherche: str = "", favoris: bool = False, limite: int = 500, personne: int = 0) -> list[dict]:
        motif = _echapper(recherche.strip())
        lignes = self.cx.execute(
            "SELECT id, cree_le, question, methode_nom, suite_de, personne_id, domaine, favori, moteur, tirees, analyse, notes "
            "FROM consultations WHERE (question LIKE ? ESCAPE '\\' OR methode_nom LIKE ? ESCAPE '\\' "
            "OR interpretation LIKE ? ESCAPE '\\' OR notes LIKE ? ESCAPE '\\' "
            "OR json_extract(analyse, '$.personne.nom') LIKE ? ESCAPE '\\') AND (? = 0 OR favori = 1) "
            "AND (? = 0 OR personne_id = ?) "
            "ORDER BY cree_le DESC, id DESC LIMIT ?", (*[motif] * 5, int(favoris), personne, personne, limite)).fetchall()
        resultat = []
        for ligne in lignes:
            element = dict(ligne)
            analyse = json.loads(element.pop("analyse"))
            element["personne"] = (analyse.get("personne") or {}).get("nom", "")
            element["cartes"] = [c["nom"] for c in analyse.get("cartes", [])]
            element["nombre"] = len(json.loads(element.pop("tirees")))
            resultat.append(element)
        return resultat

    def supprimer(self, identifiant: int) -> None:
        with self.cx:
            self.cx.execute("UPDATE consultations SET suite_de = NULL WHERE suite_de = ?", (identifiant,))
            self.cx.execute("DELETE FROM consultations WHERE id = ?", (identifiant,))
        self._effacer_traces()

    def tout_supprimer(self) -> None:
        with self.cx:
            self.cx.execute("DELETE FROM consultations")
        self._effacer_traces()

    # Personnes qui consultent
    def personnes(self) -> list[dict]:
        return [{**dict(x), "fiche": json.loads(x["fiche"])} for x in self.cx.execute(
            "SELECT id, nom, naissance, pays, fiche, cree_le FROM personnes ORDER BY nom COLLATE NOCASE, id")]

    def personne(self, identifiant: int) -> dict:
        return next((p for p in self.personnes() if p["id"] == identifiant), {})

    def enregistrer_personne(self, p: dict, identifiant: int = 0) -> int:
        fiche = json.dumps(p.get("fiche") or {}, ensure_ascii=False)
        with self.cx:
            if identifiant > 0:
                self.cx.execute("UPDATE personnes SET nom = ?, naissance = ?, pays = ?, fiche = ? WHERE id = ?",
                                (p["nom"], p["naissance"], p["pays"], fiche, identifiant))
                return identifiant
            return self.cx.execute("INSERT INTO personnes (nom, naissance, pays, fiche, cree_le) VALUES (?, ?, ?, ?, ?)",
                                   (p["nom"], p["naissance"], p["pays"], fiche, maintenant())).lastrowid

    def supprimer_personne(self, identifiant: int, avec_consultations: bool = False) -> None:
        with self.cx:
            if avec_consultations:
                self.cx.execute("DELETE FROM consultations WHERE personne_id = ?", (identifiant,))
                self.cx.execute("UPDATE consultations SET suite_de = NULL WHERE suite_de NOT IN (SELECT id FROM consultations)")
            self.cx.execute("UPDATE consultations SET personne_id = NULL WHERE personne_id = ?", (identifiant,))
            self.cx.execute("DELETE FROM cartes_du_jour WHERE personne = ?", (identifiant,))
            self.cx.execute("DELETE FROM personnes WHERE id = ?", (identifiant,))
        self._effacer_traces()

    def analyses_de(self, personne: int, limite: int = 12, sauf: int = 0) -> list[dict]:
        """Analyses les plus récentes d'une personne, de la plus récente à la plus ancienne."""
        return [json.loads(x["analyse"]) for x in self.cx.execute(
            "SELECT analyse FROM consultations WHERE personne_id = ? AND id != ? ORDER BY cree_le DESC, id DESC LIMIT ?", (personne, sauf, limite))]

    # Carte du jour
    def carte_du_jour(self, jour: str, personne: int) -> dict | None:
        x = self.cx.execute("SELECT * FROM cartes_du_jour WHERE jour = ? AND personne = ?", (jour, personne)).fetchone()
        return dict(x) if x else None

    def noter_carte_du_jour(self, jour: str, personne: int, jeu: str, numero: int, envers: bool) -> None:
        with self.cx:  # la première carte tirée est la bonne : on ne la remplace pas
            self.cx.execute("INSERT OR IGNORE INTO cartes_du_jour (jour, personne, jeu, numero, envers) VALUES (?, ?, ?, ?, ?)",
                            (jour, personne, jeu, numero, int(envers)))

    def annoter_carte_du_jour(self, jour: str, personne: int, note: str) -> None:
        with self.cx:
            self.cx.execute("UPDATE cartes_du_jour SET note = ? WHERE jour = ? AND personne = ?", (note, jour, personne))

    def toutes_cartes_du_jour(self, personne: int) -> list[dict]:
        return [dict(x) for x in self.cx.execute("SELECT * FROM cartes_du_jour WHERE personne = ? ORDER BY jour", (personne,))]

    def cartes_du_mois(self, mois: str, personne: int) -> list[dict]:
        return [dict(x) for x in self.cx.execute(
            "SELECT * FROM cartes_du_jour WHERE personne = ? AND jour LIKE ? ORDER BY jour", (personne, f"{mois}-%"))]

    # Journal
    def ecrire_journal(self, titre: str, texte: str, humeur: str = "", identifiant: int | None = None,
                       consultation: int | None = None) -> int:
        date = maintenant()
        with self.cx:
            if identifiant:
                self.cx.execute("UPDATE journal SET titre = ?, texte = ?, humeur = ?, modifie_le = ? WHERE id = ?",
                                (titre, texte, humeur, date, identifiant))
                return identifiant
            return self.cx.execute(
                "INSERT INTO journal (cree_le, modifie_le, titre, texte, humeur, consultation) VALUES (?,?,?,?,?,?)",
                (date, date, titre, texte, humeur, consultation)).lastrowid

    def lire_journal(self, recherche: str = "") -> list[dict]:
        motif = _echapper(recherche.strip())
        return [dict(x) for x in self.cx.execute(
            "SELECT j.*, c.question AS question FROM journal j LEFT JOIN consultations c ON c.id = j.consultation "
            "WHERE j.titre LIKE ? ESCAPE '\\' OR j.texte LIKE ? ESCAPE '\\' ORDER BY j.cree_le DESC, j.id DESC", (motif, motif))]

    def supprimer_journal(self, identifiant: int) -> None:
        with self.cx:
            self.cx.execute("DELETE FROM journal WHERE id = ?", (identifiant,))
        self._effacer_traces()

    # Notes personnelles sur les cartes
    def note_carte(self, jeu: str, numero: int) -> str:
        ligne = self.cx.execute("SELECT texte FROM notes_cartes WHERE jeu = ? AND numero = ?", (jeu, numero)).fetchone()
        return ligne["texte"] if ligne else ""

    def noter_carte(self, jeu: str, numero: int, texte: str) -> None:
        with self.cx:
            if texte.strip():
                self.cx.execute("INSERT OR REPLACE INTO notes_cartes VALUES (?, ?, ?)", (jeu, numero, texte))
            else:
                self.cx.execute("DELETE FROM notes_cartes WHERE jeu = ? AND numero = ?", (jeu, numero))

    # Réglages
    def reglages(self) -> dict:
        valeurs = dict(REGLAGES)
        for cle, brut in self.cx.execute("SELECT cle, valeur FROM reglages"):
            if cle in valeurs:
                valeurs[cle] = json.loads(brut)
        return valeurs

    def regler(self, cle: str, valeur) -> None:
        if cle not in REGLAGES:
            raise KeyError(cle)
        with self.cx:
            self.cx.execute("INSERT OR REPLACE INTO reglages VALUES (?, ?)", (cle, json.dumps(valeur)))

    # Statistiques descriptives
    def statistiques(self) -> dict:
        lignes = self.cx.execute("SELECT cree_le, domaine, methode_nom, analyse FROM consultations").fetchall()
        methodes, domaines, cartes, mois, tons = Counter(), Counter(), Counter(), Counter(), Counter()
        total = 0
        for ligne in lignes:
            methodes[ligne["methode_nom"]] += 1
            domaines[ligne["domaine"]] += 1
            mois[ligne["cree_le"][:7]] += 1
            for c in json.loads(ligne["analyse"]).get("cartes", []):
                if c["nature"] != "theme":
                    cartes[(c["numero"], c["nom"])] += 1
                    tons["favorable" if c["base"] > 0 else "defavorable" if c["base"] < 0 else "neutre"] += 1
                    total += 1
        return {"consultations": len(lignes), "cartes_tirees": total,
                "favoris": self.cx.execute("SELECT COUNT(*) FROM consultations WHERE favori = 1").fetchone()[0],
                "journal": self.cx.execute("SELECT COUNT(*) FROM journal").fetchone()[0],
                "methodes": [{"nom": k, "nombre": v} for k, v in methodes.most_common(6)],
                "domaines": [{"nom": k, "nombre": v} for k, v in domaines.most_common()],
                "cartes": [{"numero": k[0], "nom": k[1], "nombre": v} for k, v in cartes.most_common(8)],
                "mois": [{"nom": k, "nombre": v} for k, v in sorted(mois.items())[-12:]],
                "tons": {k: tons[k] for k in ("favorable", "neutre", "defavorable")}}

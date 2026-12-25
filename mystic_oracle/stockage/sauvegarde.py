"""Sauvegarde et restauration de toutes les données personnelles dans une seule archive."""

from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from .. import __version__

FICHIERS = ("personnalisation.json", "tirages_perso.json")
NOM_BASE = "donnees.sqlite3"
TAILLE_MAX = 2 * 1024**3


class ErreurSauvegarde(ValueError):
    pass


def sauvegarder(dossier: Path, destination: Path) -> None:
    dossier = Path(dossier)
    with tempfile.TemporaryDirectory() as temporaire:
        copie = Path(temporaire) / NOM_BASE
        source, cible = sqlite3.connect(dossier / NOM_BASE), sqlite3.connect(copie)
        source.backup(cible)
        cible.close()
        source.close()
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifeste.json", json.dumps({"application": "mystic-oracle-ai", "version": __version__}))
            archive.write(copie, NOM_BASE)
            for nom in FICHIERS:
                if (dossier / nom).exists():
                    archive.write(dossier / nom, nom)
            for fichier in sorted((dossier / "jeux").rglob("*")):
                if fichier.is_file():
                    archive.write(fichier, fichier.relative_to(dossier).as_posix())


def restaurer(archive: Path, dossier: Path) -> None:
    """Contrôle entièrement l'archive avant de remplacer quoi que ce soit. La base doit être fermée."""
    dossier = Path(dossier)
    with tempfile.TemporaryDirectory(dir=dossier) as temporaire:
        temp = Path(temporaire)
        try:
            with zipfile.ZipFile(archive) as z:
                if json.loads(z.read("manifeste.json")).get("application") != "mystic-oracle-ai":
                    raise ErreurSauvegarde("Cette archive ne vient pas de Mystic Oracle AI.")
                if sum(i.file_size for i in z.infolist()) > TAILLE_MAX:
                    raise ErreurSauvegarde("Cette archive est trop volumineuse.")
                for entree in z.infolist():
                    chemin = PurePosixPath(entree.filename)
                    if entree.is_dir() or entree.filename == "manifeste.json":
                        continue
                    if chemin.is_absolute() or ".." in chemin.parts or ":" in entree.filename or "\\" in entree.filename:
                        raise ErreurSauvegarde("Cette archive contient un chemin interdit.")
                    if entree.filename not in (NOM_BASE, *FICHIERS) and chemin.parts[0] != "jeux":
                        continue
                    (temp / chemin).parent.mkdir(parents=True, exist_ok=True)
                    (temp / chemin).write_bytes(z.read(entree))
            cx = sqlite3.connect(temp / NOM_BASE)
            try:
                if cx.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ErreurSauvegarde("La base sauvegardée est endommagée.")
                cx.execute("SELECT COUNT(*) FROM consultations").fetchone()
            finally:
                cx.close()
            for nom in FICHIERS:
                if (temp / nom).exists():
                    json.loads((temp / nom).read_text(encoding="utf-8"))
        except (zipfile.BadZipFile, KeyError, OSError, sqlite3.Error, json.JSONDecodeError) as err:
            raise ErreurSauvegarde("Cette archive est illisible ou incomplète.") from err
        shutil.copy2(temp / NOM_BASE, dossier / (NOM_BASE + ".nouveau"))
        for suite in ("-wal", "-shm"):  # un journal de l'ancienne base ne doit pas s'appliquer à la nouvelle
            (dossier / (NOM_BASE + suite)).unlink(missing_ok=True)
        (dossier / (NOM_BASE + ".nouveau")).replace(dossier / NOM_BASE)
        for nom in FICHIERS:
            (dossier / nom).unlink(missing_ok=True)
            if (temp / nom).exists():
                shutil.copy2(temp / nom, dossier / nom)
        shutil.rmtree(dossier / "jeux", ignore_errors=True)
        if (temp / "jeux").exists():
            shutil.copytree(temp / "jeux", dossier / "jeux")

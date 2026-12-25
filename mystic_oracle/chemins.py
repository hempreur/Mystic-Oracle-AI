"""Emplacements des ressources livrées et des données de l'utilisateur."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DONNEES = RACINE / "data"
RESSOURCES = RACINE / "ressources"


def dossier_utilisateur() -> Path:
    """Dossier privé et inscriptible (jamais le dossier d'installation)."""
    force = os.environ.get("MYSTIC_ORACLE_HOME")
    if force:
        base = Path(force)
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "MysticOracleAI"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "mystic-oracle-ai"
    base.mkdir(parents=True, exist_ok=True)
    return base


def lire_json(chemin: Path):
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


def ecrire_json(chemin: Path, contenu) -> None:
    """Écriture atomique : un arrêt brutal ne laisse pas de fichier tronqué."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temporaire, chemin)

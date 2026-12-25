"""Recherche d'une nouvelle version, uniquement quand l'utilisateur la demande. Rien n'est téléchargé ni installé."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

DEPOT = "hempreur/Mystic-Oracle-AI"
ADRESSE = f"https://api.github.com/repos/{DEPOT}/releases/latest"
PAGE = f"https://github.com/{DEPOT}/releases"


class ErreurMiseAJour(RuntimeError):
    pass


def numero(version: str) -> tuple[int, ...]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", version.strip())
    if not m:
        raise ErreurMiseAJour("Le numéro de la version publiée est illisible.")
    return tuple(int(x or 0) for x in m.groups())


def verifier(actuelle: str, adresse: str = ADRESSE, delai: float = 12) -> dict:
    """La requête ne contient aucune donnée personnelle, seulement le nom du logiciel."""
    requete = urllib.request.Request(adresse, headers={"User-Agent": "MysticOracleAI", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(requete, timeout=delai) as reponse:
            publiee = str(json.loads(reponse.read(2_000_000))["tag_name"])
    except urllib.error.HTTPError as err:
        if err.code == 404:
            raise ErreurMiseAJour("Aucune version n'est publiée pour le moment.") from err
        raise ErreurMiseAJour("GitHub refuse la demande pour l'instant. Réessayez plus tard.") from err
    except (OSError, ValueError, KeyError, TypeError) as err:
        raise ErreurMiseAJour("GitHub est injoignable. Vérifiez votre connexion à internet.") from err
    nouvelle = numero(publiee) > numero(actuelle)
    return {"nouvelle": nouvelle, "version": publiee.lstrip("v"), "page": PAGE + "/latest",
            "texte": f"La version {publiee.lstrip('v')} est disponible." if nouvelle else f"Vous avez la dernière version ({actuelle})."}

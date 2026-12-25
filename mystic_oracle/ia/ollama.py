"""Client Ollama strictement local, avec génération progressive et annulation immédiate."""

from __future__ import annotations

import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path

OBSERVATION = 160  # caractères retenus avant le premier affichage
_ANGLAIS = frozenset("the to and of is this that user i let me need first they so should with for are it's want wants".split())
_FRANCAIS = frozenset("le la les un une des de du et est vous votre vos dans que qui pour ce cette sur avec il elle".split())
HOTES_LOCAUX = {"127.0.0.1", "localhost", "::1"}


class ErreurIA(RuntimeError):
    """Message d'erreur destiné à l'utilisateur."""


class Annulee(Exception):
    pass


class Annulation:
    """Jeton d'annulation : ferme la connexion, ce qui arrête aussi le calcul côté Ollama."""

    def __init__(self):
        self._evenement = threading.Event()
        self._prise: socket.socket | None = None

    def suivre(self, prise: socket.socket | None) -> None:
        self._prise = prise
        if self._evenement.is_set():
            self.annuler()

    def annuler(self) -> None:
        self._evenement.set()
        if self._prise is not None:
            try:
                self._prise.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    @property
    def active(self) -> bool:
        return self._evenement.is_set()


def est_distant(modele: str) -> bool:
    """Les modèles « cloud » d'Ollama enverraient la question hors de l'ordinateur."""
    return modele.lower().endswith("cloud")


class ClientOllama:
    def __init__(self, hote: str = "127.0.0.1", port: int = 11434):
        if hote not in HOTES_LOCAUX:
            raise ErreurIA("Seule une adresse locale est autorisée, afin que vos questions restent sur cet ordinateur.")
        self.hote, self.port = hote, port

    def _requete(self, methode: str, chemin: str, corps: dict | None = None, delai: float = 5,
                 annulation: Annulation | None = None) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
        connexion = http.client.HTTPConnection(self.hote, self.port, timeout=delai)
        etabli = False
        try:
            connexion.connect()
            etabli = True
            if annulation:
                annulation.suivre(connexion.sock)
            donnees = json.dumps(corps).encode() if corps is not None else None
            connexion.request(methode, chemin, donnees, {"Content-Type": "application/json"})
            reponse = connexion.getresponse()
        except (OSError, http.client.HTTPException) as err:
            connexion.close()
            if annulation and annulation.active:
                raise Annulee from err
            # Sous Windows, un port local fermé fait expirer la connexion au lieu de la refuser.
            if etabli and isinstance(err, TimeoutError):
                raise ErreurIA("Ollama n'a pas répondu à temps.") from err
            raise ErreurIA("Ollama n'est pas démarré sur cet ordinateur.") from err
        if reponse.status >= 400:
            brut = reponse.read(4000)
            connexion.close()
            try:
                detail = json.loads(brut).get("error", "")
            except (ValueError, AttributeError):
                detail = brut.decode(errors="replace")
            raise ErreurIA(_expliquer(str(detail), reponse.status))
        return connexion, reponse

    def _simple(self, methode: str, chemin: str, corps: dict | None = None, delai: float = 5) -> dict:
        connexion, reponse = self._requete(methode, chemin, corps, delai)
        try:
            brut = reponse.read()
            return json.loads(brut) if brut else {}
        except (OSError, ValueError, http.client.HTTPException) as err:
            raise ErreurIA("Réponse illisible d'Ollama.") from err
        finally:
            connexion.close()

    def _flux(self, chemin: str, corps: dict, annulation: Annulation, delai: float) -> Iterator[dict]:
        connexion, reponse = self._requete("POST", chemin, corps, delai, annulation)
        try:
            for ligne in reponse:
                if annulation.active:
                    raise Annulee
                if not ligne.strip():
                    continue
                element = json.loads(ligne)
                if element.get("error"):
                    raise ErreurIA(_expliquer(str(element["error"]), 500))
                yield element
            if annulation.active:
                raise Annulee
        except TimeoutError as err:
            raise ErreurIA("Le modèle a mis trop de temps à répondre.") from err
        except (OSError, ValueError, http.client.HTTPException) as err:
            if annulation.active:
                raise Annulee from err
            raise ErreurIA("La connexion avec Ollama a été interrompue.") from err
        finally:
            connexion.close()

    def version(self) -> str:
        return str(self._simple("GET", "/api/version", delai=2).get("version", "?"))

    def modeles(self) -> list[dict]:
        liste = self._simple("GET", "/api/tags").get("models") or []
        return [{"nom": m["name"], "taille_go": round(m.get("size", 0) / 1e9, 1),
                 "quantification": (m.get("details") or {}).get("quantization_level", "")}
                for m in liste if not est_distant(m["name"]) and not m.get("remote_host")]

    def discuter(self, modele: str, messages: list[dict], annulation: Annulation, *, materiel: str = "auto",
                 contexte: int = 8192, longueur: int = 1300, temperature: float = 0.7,
                 conserver: str = "5m") -> Iterator[str]:
        """Produit le texte au fil de la génération, sans le raisonnement interne du modèle."""
        if est_distant(modele):
            raise ErreurIA("Ce modèle s'exécute dans le cloud. Mystic Oracle AI n'utilise que des modèles locaux.")
        options = {"num_ctx": contexte, "num_predict": longueur, "temperature": temperature,
                   "top_p": 0.9, "repeat_penalty": 1.1}
        if materiel == "cpu":
            options["num_gpu"] = 0
        elif materiel == "gpu":
            options["num_gpu"] = 999
        corps = {"model": modele, "messages": messages, "stream": True, "think": False,
                 "options": options, "keep_alive": conserver}
        filtre = FiltreReflexion()
        debut, controle, coupee = "", False, False
        for element in self._flux("/api/chat", corps, annulation, 600):
            texte = filtre.ajouter((element.get("message") or {}).get("content", ""))
            coupee = element.get("done_reason") == "length"
            if controle:
                if texte:
                    yield texte
                continue
            # Les premiers mots sont retenus le temps de vérifier que le modèle répond bien en français.
            debut += texte
            if len(debut) >= OBSERVATION:
                controle = True
                _verifier_langue(debut)
                yield debut
        reste = filtre.terminer()
        if not controle:
            reste = debut + reste
            if not reste.strip():
                raise ErreurIA("Le modèle n'a renvoyé aucun texte.")
            _verifier_langue(reste)
        if reste:
            yield reste
        if coupee:
            yield "\n\n*Texte interrompu : le modèle a atteint la longueur maximale.*"

    def telecharger(self, modele: str, annulation: Annulation) -> Iterator[dict]:
        if est_distant(modele):
            raise ErreurIA("Ce modèle s'exécute dans le cloud et n'est pas proposé ici.")
        for e in self._flux("/api/pull", {"model": modele, "stream": True}, annulation, 300):
            total, fait = e.get("total") or 0, e.get("completed") or 0
            yield {"etat": e.get("status", ""), "total": total, "fait": fait}

    def supprimer(self, modele: str) -> None:
        self._simple("DELETE", "/api/delete", {"model": modele}, 30)

    def liberer(self, modele: str) -> None:
        """Décharge le modèle de la mémoire vive et de la carte graphique."""
        self._simple("POST", "/api/generate", {"model": modele, "keep_alive": 0}, 30)


class FiltreReflexion:
    """Retire les blocs <think>…</think> même s'ils sont découpés entre plusieurs fragments."""

    def __init__(self):
        self.tampon, self.dedans = "", False

    def ajouter(self, fragment: str) -> str:
        self.tampon += fragment
        sortie = ""
        while self.tampon:
            balise = "</think>" if self.dedans else "<think>"
            i = self.tampon.find(balise)
            if i >= 0:
                if not self.dedans:
                    sortie += self.tampon[:i]
                self.tampon = self.tampon[i + len(balise):]
                self.dedans = not self.dedans
                continue
            garde = next((n for n in range(len(balise) - 1, 0, -1) if self.tampon.endswith(balise[:n])), 0)
            pret = self.tampon[:len(self.tampon) - garde]
            self.tampon = self.tampon[len(pret):]
            return sortie + ("" if self.dedans else pret)
        return sortie

    def terminer(self) -> str:
        reste = "" if self.dedans else self.tampon
        self.tampon = ""
        return reste


def _verifier_langue(texte: str) -> None:
    """Certains modèles « raisonnent » à voix haute, en anglais, même quand on leur demande de ne pas le faire."""
    mots = re.findall(r"[a-zàâçéèêëîïôûùœ']+", texte.lower())
    anglais, francais = (sum(m in liste for m in mots) for liste in (_ANGLAIS, _FRANCAIS))
    if anglais >= 4 and anglais > francais:
        raise ErreurIA("Ce modèle raisonne en anglais au lieu de rédiger la lecture. Choisissez-en un autre dans les paramètres.")


def _expliquer(detail: str, statut: int) -> str:
    bas = detail.lower()
    if statut == 404 or "not found" in bas:
        return "Ce modèle n'est pas installé. Téléchargez-le depuis les paramètres."
    if "memory" in bas:
        return "Mémoire insuffisante pour ce modèle. Choisissez un modèle plus léger ou le mode CPU."
    if "newer version" in bas or "requires" in bas:
        return "Ce modèle demande une version plus récente d'Ollama."
    return f"Ollama signale une erreur : {re.sub(r'\s+', ' ', detail)[:200] or statut}"


def trouver_ollama() -> str | None:
    trouve = shutil.which("ollama")
    if trouve:
        return trouve
    if sys.platform == "win32":
        for base in (os.environ.get("LOCALAPPDATA"), os.environ.get("ProgramFiles")):
            for sous in ("Programs/Ollama/ollama.exe", "Ollama/ollama.exe"):
                if base and (Path(base) / sous).is_file():
                    return str(Path(base) / sous)
    return None


def demarrer_ollama(client: ClientOllama, attente: float = 15) -> bool:
    """Lance le service local s'il est installé, puis attend qu'il réponde."""
    executable = trouver_ollama()
    if not executable:
        return False
    # Sans fenêtre, et à la priorité normale : l'interface, elle, passe légèrement devant.
    options = {"creationflags": 0x08000000 | 0x00000020} if sys.platform == "win32" else {"start_new_session": True}
    try:
        subprocess.Popen([executable, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **options)
    except OSError:
        return False
    fin = time.monotonic() + attente
    while time.monotonic() < fin:
        try:
            client.version()
            return True
        except ErreurIA:
            time.sleep(0.4)
    return False

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from mystic_oracle.ia import materiel
from mystic_oracle.ia.ollama import Annulation, Annulee, ClientOllama, ErreurIA, FiltreReflexion


class FauxOllama(ThreadingHTTPServer):
    """Reproduit les réponses de l'API d'Ollama, y compris ses erreurs."""
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Reponse)
        self.reponse = ["Bonjour ", "à vous."]
        self.erreur = None
        self.erreur_en_cours = None
        self.fin = "stop"
        self.pause = 0.0
        self.requetes = []
        self.coupures = 0


class Reponse(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, corps):
        brut = json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(brut)))
        self.end_headers()
        self.wfile.write(brut)

    def do_GET(self):
        if self.path == "/api/version":
            return self._json(200, {"version": "0.13.1"})
        self._json(200, {"models": [{"name": "qwen3:4b-instruct", "size": 2.5e9, "details": {"quantization_level": "Q4_K_M"}},
                                    {"name": "gpt-oss:120b-cloud", "size": 0}]})

    def do_POST(self):
        s = self.server
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        s.requetes.append((self.path, corps))
        if s.erreur:
            return self._json(*s.erreur)
        self.send_response(200)
        self.end_headers()
        try:
            if self.path == "/api/pull":
                for fait in (0, 5e8, 1e9):
                    self._ligne({"status": "pulling", "total": 1e9, "completed": fait})
                return self._ligne({"status": "success"})
            for morceau in s.reponse:
                self._ligne({"message": {"role": "assistant", "content": morceau}, "done": False})
                time.sleep(s.pause)
            if s.erreur_en_cours:
                return self._ligne({"error": s.erreur_en_cours})
            self._ligne({"message": {"content": ""}, "done": True, "done_reason": s.fin})
        except OSError:
            s.coupures += 1

    def _ligne(self, corps):
        self.wfile.write(json.dumps(corps).encode() + b"\n")
        self.wfile.flush()


@pytest.fixture
def serveur():
    s = FauxOllama()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.shutdown()


@pytest.fixture
def client(serveur):
    return ClientOllama(port=serveur.server_port)


def test_etat_et_modeles_locaux_seulement(client):
    assert client.version() == "0.13.1"
    assert [m["nom"] for m in client.modeles()] == ["qwen3:4b-instruct"]


def test_generation_et_options(client, serveur):
    assert "".join(client.discuter("m", [], Annulation(), materiel="cpu", longueur=99)) == "Bonjour à vous."
    corps = serveur.requetes[-1][1]
    assert corps["options"]["num_gpu"] == 0 and corps["options"]["num_predict"] == 99 and corps["think"] is False
    list(client.discuter("m", [], Annulation()))
    assert "num_gpu" not in serveur.requetes[-1][1]["options"]


def test_erreurs_lisibles(client, serveur):
    for erreur, attendu in [((404, {"error": "model 'x' not found"}), "pas installé"),
                            ((500, {"error": "model requires more system memory (9 GiB)"}), "Mémoire insuffisante"),
                            ((412, {"error": "requires a newer version of Ollama"}), "plus récente")]:
        serveur.erreur = erreur
        with pytest.raises(ErreurIA, match=attendu):
            list(client.discuter("x", [], Annulation()))
    serveur.erreur, serveur.erreur_en_cours = None, "out of memory"
    with pytest.raises(ErreurIA, match="Mémoire"):
        list(client.discuter("x", [], Annulation()))


def test_ollama_absent():
    with pytest.raises(ErreurIA, match="pas démarré"):
        ClientOllama(port=1).version()


def test_annulation_immediate(client, serveur):
    serveur.reponse, serveur.pause = ["mot " * 50] * 500, 0.05
    jeton, recus = Annulation(), []
    threading.Timer(0.3, jeton.annuler).start()
    debut = time.monotonic()
    with pytest.raises(Annulee):
        for t in client.discuter("m", [], jeton):
            recus.append(t)
    assert recus and time.monotonic() - debut < 1.5
    fin = time.monotonic() + 3
    while not serveur.coupures and time.monotonic() < fin:
        time.sleep(0.05)
    assert serveur.coupures  # le calcul est aussi interrompu côté serveur


def test_telechargement(client):
    etapes = list(client.telecharger("m", Annulation()))
    assert [e["fait"] for e in etapes][:3] == [0, 5e8, 1e9]


def test_rien_ne_sort_de_l_ordinateur(client, serveur):
    with pytest.raises(ErreurIA):
        ClientOllama("example.com")
    for action in (lambda: list(client.discuter("gpt-oss:120b-cloud", [], Annulation())),
                   lambda: list(client.telecharger("gpt-oss:120b-cloud", Annulation()))):
        with pytest.raises(ErreurIA, match="cloud"):
            action()
    assert serveur.requetes == []


def test_raisonnement_en_anglais_refuse(client, serveur):
    """Comportement réellement observé avec qwen3:4b, malgré « think: false »."""
    serveur.reponse = ["Okay, let me try to work through this step by step. ", "The user wants an interpretation in French for their ",
                       "question. First, I need to make sure I understand all the elements here. ", "The method is chronological."]
    recus = []
    with pytest.raises(ErreurIA, match="anglais"):
        for t in client.discuter("m", [], Annulation()):
            recus.append(t)
    assert recus == []
    serveur.reponse = ["## Réponse à votre question\n", "Votre vie sentimentale traverse une étape où la confiance se construit. " * 4]
    assert "".join(client.discuter("m", [], Annulation())) == "".join(serveur.reponse)


def test_coupure_signalee(client, serveur):
    serveur.fin = "length"
    assert "longueur maximale" in "".join(client.discuter("m", [], Annulation()))


def test_filtre_reflexion():
    f = FiltreReflexion()
    assert "".join(map(f.ajouter, ["a<th", "ink>secret</", "think>b", " < c"])) + f.terminer() == "ab < c"


@pytest.mark.parametrize("ram,vram,modele", [(16, 8, "qwen3:8b"), (15.8, 7.8, "qwen3:8b"), (16, 0, "qwen3:4b-instruct"),
                                            (32, 16, "qwen3:14b"), (6, 0, "qwen3:1.7b")])
def test_modele_conseille(ram, vram, modele):
    assert materiel.recommander_modele({"ram_go": ram, "vram_go": vram}) == modele
    assert modele in {m["nom"] for m in materiel.catalogue()}


def test_materiel_et_licences():
    assert materiel.detecter()["ram_go"] > 0
    assert all(m["licence"] and m["taille_go"] and m["ram_go"] for m in materiel.catalogue())

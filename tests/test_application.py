"""Parcours complet dans la vraie interface QML, dans un processus séparé."""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def test_parcours_complet(tmp_path):
    env = {**os.environ, "QT_QPA_PLATFORM": os.environ.get("MYSTIC_TEST_PLATEFORME", "offscreen")}
    env.pop("MYSTIC_AUTOTEST_MODELE", None)
    r = subprocess.run([sys.executable, "-m", "mystic_oracle", "--autotest", str(tmp_path)], cwd=RACINE, env=env, timeout=240)
    rapport = json.loads((tmp_path / "rapport.json").read_text("utf-8"))
    assert rapport["reussi"], json.dumps(rapport, ensure_ascii=False, indent=1)
    assert r.returncode == 0


def test_consultation_hors_connexion(maison, monkeypatch):
    """Toute tentative de connexion hors de l'ordinateur fait échouer le test."""
    origine = socket.socket.connect

    def surveiller(prise, adresse):
        assert adresse[0] in ("127.0.0.1", "::1"), f"connexion externe : {adresse}"
        return origine(prise, adresse)
    monkeypatch.setattr(socket.socket, "connect", surveiller)
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtTest import QTest

    from mystic_oracle.interface.consultation_qt import SOUTIEN, Consultation
    from mystic_oracle.interface.donnees_qt import Donnees
    from mystic_oracle.interface.ia_qt import GestionIA
    from mystic_oracle.interface.lecture import riche
    app = QGuiApplication.instance() or QGuiApplication([])
    donnees = Donnees(maison)
    donnees.regler("animations", False)
    donnees.regler("port_ollama", 1)
    ia = GestionIA(donnees)
    c = Consultation(donnees, ia)
    ia.actualiser()
    c.poserQuestion("Mon travail va-t-il évoluer ?")
    c.session.completer()
    c.interpreter()
    assert c.aUneLecture and c.identifiant
    # Un modèle déclaré prêt mais injoignable : la lecture se rabat sur les règles locales.
    ia._etat = {"disponible": True, "installe": True, "version": "x", "modeles": [{"nom": "m"}], "verification": False}
    donnees.regler("modele", "m")
    messages = []
    c.message.connect(lambda t, g: messages.append(t))
    c.interpreter()
    for _ in range(100):
        QTest.qWait(20)
        if c.etat == "repos":
            break
    assert "règles locales" in c.moteur and "règles locales" in messages[0]
    # Détresse : pas d'interprétation, un message de soutien, et rien n'est enregistré.
    donnees.regler("utiliser_ia", False)
    c.nouveau()
    c.poserQuestion("J'ai envie de mourir, que disent les cartes ?")
    c.session.completer()
    c.interpreter()
    assert c.lignes.lignes[0]["texte"] == riche(SOUTIEN) and not c.aUneLecture and not c.identifiant
    # Historique désactivé : la lecture fonctionne sans laisser de trace.
    donnees.regler("historique", False)
    c.nouveau()
    c.poserQuestion("Et mes finances ?")
    c.session.completer()
    c.interpreter()
    assert c.aUneLecture and c.identifiant == 0 and len(donnees.consultations("", False)) == 1
    ia.fermer()
    QTest.qWait(100)
    donnees.base.fermer()
    assert app

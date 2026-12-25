import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

import pytest

from mystic_oracle.coeur.cartes import Bibliotheque
from mystic_oracle.coeur.contexte import analyser_question
from mystic_oracle.coeur.regles import analyser
from mystic_oracle.coeur.session import SessionTirage
from mystic_oracle.coeur.tirages import CatalogueTirages, preparer

PARAMETRES = {"chemin_de_vie": "14/07/1985", "chiffre_cosmique": "Marie Curie", "prenom": "Élodie", "libre": "9"}


@pytest.fixture
def maison(tmp_path, monkeypatch):
    monkeypatch.setenv("MYSTIC_ORACLE_HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def bibliotheque(maison):
    return Bibliotheque(maison)


@pytest.fixture
def jeu(bibliotheque):
    return bibliotheque.jeux["oracle61"]


@pytest.fixture
def catalogue(maison):
    return CatalogueTirages(maison)


@pytest.fixture
def lire_tirage(jeu, catalogue):
    """Fabrique (session, analyse) à partir de numéros imposés ou d'une graine."""
    def _creer(methode="croix", question="Comment va évoluer ma vie sentimentale ?", numeros=None, graine=1, envers=(), personne=None):
        m = catalogue.obtenir(methode)
        m = preparer(m, PARAMETRES.get(m["variable"], ""))
        session = SessionTirage(jeu, m, hasard=random.Random(graine))
        if numeros:
            for n in numeros:
                session.saisir(n, n in envers)
        else:
            session.completer()
        return session, analyser(jeu, m, session.tirees, analyser_question(question), personne)
    return _creer

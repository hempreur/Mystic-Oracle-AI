import inspect
import random
from collections import Counter

import pytest

from mystic_oracle.coeur import session as module_session
from mystic_oracle.coeur.session import SessionTirage
from mystic_oracle.coeur.tirages import ErreurTirage, chemin_de_vie, chiffre_cosmique, preparer
from tests.conftest import PARAMETRES


def test_aucun_doublon_dans_toutes_les_methodes(jeu, catalogue):
    for methode in catalogue.tous():
        m = preparer(methode, PARAMETRES.get(methode["variable"], ""))
        for graine in range(20):
            s = SessionTirage(jeu, m, carte_theme=6 if m["carte_theme"] else None, hasard=random.Random(graine))
            s.couper()
            s.completer()
            for _ in range(3):
                s.ajouter_carte(1)
            if m["recouvrement"]:
                s.ajouter_carte(1, "recouvrement")
            numeros = [c.numero for c in s.tirees]
            assert len(numeros) == len(set(numeros))
            assert not set(numeros) & set(s.paquet)
            assert len(numeros) + len(s.paquet) == 61


def test_choix_manuel_respecte_l_ordre_et_les_emplacements(jeu, catalogue):
    s = SessionTirage(jeu, catalogue.obtenir("croix"))
    for position, rang in enumerate((10, 0, 30, 57, 5), 1):
        attendue = s.paquet[rang]
        carte = s.choisir(rang)
        assert (carte.numero, carte.position, carte.ordre) == (attendue, position, position)
    assert s.complet
    with pytest.raises(ErreurTirage):
        s.choisir(0)
    with pytest.raises(ErreurTirage):
        s.melanger()


def test_melange_uniforme(jeu, catalogue):
    """Chaque carte doit apparaître en tête à fréquence comparable."""
    s = SessionTirage(jeu, catalogue.obtenir("une_carte"), hasard=random.Random(42))
    tetes = Counter()
    for _ in range(12200):
        s.melanger()
        tetes[s.paquet[0]] += 1
    assert len(tetes) == 61
    khi2 = sum((n - 200) ** 2 / 200 for n in tetes.values())
    assert khi2 < 100  # 60 degrés de liberté, seuil à 0,1 %


def test_melange_par_defaut_securise_et_independant(jeu, catalogue):
    s = SessionTirage(jeu, catalogue.obtenir("croix"))
    assert isinstance(s.hasard, random.SystemRandom)
    source = inspect.getsource(module_session)
    assert "from ..ia" not in source and "import ia" not in source
    assert "question" not in inspect.signature(SessionTirage.__init__).parameters


def test_coupe_conserve_le_paquet(jeu, catalogue):
    s = SessionTirage(jeu, catalogue.obtenir("croix"))
    avant = list(s.paquet)
    s.couper(20)
    assert s.paquet == avant[20:] + avant[:20]


def test_saisie_physique(jeu, catalogue):
    s = SessionTirage(jeu, catalogue.obtenir("trois_cartes"))
    s.saisir(17)
    with pytest.raises(ErreurTirage, match="déjà présente"):
        s.saisir(17)
    with pytest.raises(ErreurTirage, match="n'existe pas"):
        s.saisir(99)
    s.saisir(8, envers=True)
    assert s.tirees[-1].envers
    assert s.annuler_derniere().numero == 8
    s.saisir(8)
    s.saisir(1)
    assert [c.numero for c in s.principales] == [17, 8, 1]


def test_orientation(jeu, catalogue):
    m = catalogue.obtenir("methode_seize")
    documentees = {n for n, c in jeu.cartes.items() if c["orientation"]["regle_documentee"]}
    assert documentees == {8, 12, 16, 18, 28, 35, 39, 44}
    for graine in range(30):
        s = SessionTirage(jeu, m, "documentee", hasard=random.Random(graine))
        assert {n for n, e in s.sens.items() if e} <= documentees
        s = SessionTirage(jeu, m, "aucune", hasard=random.Random(graine))
        assert not any(s.sens.values())
    s = SessionTirage(jeu, m, "toutes", hasard=random.Random(0))
    assert 15 < sum(s.sens.values()) < 46


def test_carte_theme_retiree_du_paquet(jeu, catalogue):
    s = SessionTirage(jeu, catalogue.obtenir("methode_six"), carte_theme=23)
    assert 23 not in s.paquet and s.tirees[0].nature == "theme"
    s.completer()
    assert len(s.tirees) == 7


def test_recouvrement(jeu, catalogue):
    s = SessionTirage(jeu, catalogue.obtenir("croix"))
    with pytest.raises(ErreurTirage):
        s.ajouter_carte(1)
    s.completer()
    s.ajouter_carte(2, "recouvrement")
    with pytest.raises(ErreurTirage, match="déjà recouverte"):
        s.ajouter_carte(2, "recouvrement")
    jour = SessionTirage(jeu, catalogue.obtenir("carte_du_jour"))
    jour.completer()
    with pytest.raises(ErreurTirage):
        jour.ajouter_carte(1, "recouvrement")


def test_calculs():
    assert chemin_de_vie("14/07/1985") == 8  # 1+4+0+7+1+9+8+5 = 35
    assert chemin_de_vie("29/11/1980") == 4  # 31
    assert chemin_de_vie("01/01/1980") == 2  # 20
    assert chemin_de_vie("09/01/2007") == 1  # 19
    assert chiffre_cosmique("Abc Def") == 3  # 21
    assert chiffre_cosmique("ÀBÇ déf") == 3
    for mauvais in ("31/02/1990", "1990", "", "01/01/2999"):
        with pytest.raises(ErreurTirage):
            chemin_de_vie(mauvais)


def test_methode_personnelle(maison, catalogue, jeu):
    from mystic_oracle.coeur.tirages import CatalogueTirages
    m = catalogue.enregistrer({"nom": "Mon tirage", "positions": [
        {"titre": "Hier", "role": "passe", "x": 0, "y": 0}, {"titre": "", "role": "conseil", "x": 1, "y": 0}]})
    relu = CatalogueTirages(maison).obtenir(m["id"])
    assert relu["positions"][1]["titre"] == "Emplacement 2" and relu["statut"] == "personnalisee"
    assert catalogue.enregistrer({"nom": "Mon tirage", "positions": m["positions"]})["id"] != m["id"]
    SessionTirage(jeu, relu).completer()
    with pytest.raises(ErreurTirage):
        catalogue.supprimer("croix")
    with pytest.raises(ErreurTirage):
        catalogue.enregistrer({"nom": "Vide", "positions": []})

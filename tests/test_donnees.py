from itertools import combinations

import pytest

from mystic_oracle.chemins import DONNEES, lire_json
from mystic_oracle.coeur.cartes import DOMAINES
from mystic_oracle.coeur.tirages import ROLES, STATUTS, _lettres, preparer
from tests.conftest import PARAMETRES


def test_61_cartes_completes(jeu):
    assert sorted(jeu.cartes) == list(range(1, 62))
    assert len({c["nom"] for c in jeu.cartes.values()}) == 61
    for c in jeu.cartes.values():
        assert c["symbolique"] and c["conseil"] and c["mots_cles"] and c["sources"]
        assert all(c["interpretations"][d] for d in DOMAINES)
        assert all(c["significations"].values())
        assert c["categorie"] in jeu.categories


def test_interpretations_distinctes_selon_le_domaine(jeu):
    for c in jeu.cartes.values():
        assert len(set(c["interpretations"].values())) == len(DOMAINES), c["nom"]


def test_chaque_carte_a_son_illustration(jeu):
    images = {jeu.image(n) for n in jeu.cartes}
    assert None not in images and len(images) == 61
    assert jeu.dos()


def test_sources_et_statuts(jeu, catalogue):
    sources = {s["id"] for s in lire_json(DONNEES / "sources.json")}
    for c in jeu.cartes.values():
        assert set(c["sources"]) <= sources
    for p in jeu.paires.values():
        assert set(p["cartes"]) <= set(jeu.cartes)
        assert p["statut"] in ("documentee", "personnalisee")
        # Une association annoncée comme documentée doit pointer vers une source.
        assert bool(p["sources"]) == (p["statut"] == "documentee")
    for t in catalogue.tous():
        assert t["statut"] in STATUTS
        assert bool(t["sources"]) == (t["statut"] != "personnalisee"), t["id"]


def test_dispositions(catalogue):
    attendus = {"carte_du_jour": 1, "oui_non": 3, "oui_non_7": 7, "croix": 5, "methode_six": 6, "methode_seize": 16,
                "astrologique": 13, "lineaire_5": 5, "lineaire_7": 7, "personnalite": 5, "pyramide_6": 6,
                "pyramide_15": 15, "pyramide_28": 28}
    for t in catalogue.tous():
        p = preparer(t, PARAMETRES.get(t["variable"], ""))["positions"]
        assert [x["n"] for x in p] == list(range(1, len(p) + 1))
        assert all(x["role"] in ROLES and x["titre"] for x in p)
        for a, b in combinations(p, 2):  # mêmes espacements que Plateau.qml
            assert abs(a["x"] - b["x"]) * 1.2 >= 1 or abs(a["y"] - b["y"]) * 1.05 >= 1, f"cartes superposées : {t['id']}"
        if t["id"] in attendus:
            assert len(p) == attendus[t["id"]]


@pytest.mark.parametrize("nom,lettres", [("Élodie", "ELODIE"), ("Jean-Noël", "JEANNOEL"), ("Cœur", "COEUR")])
def test_lettres(nom, lettres):
    assert _lettres(nom) == lettres

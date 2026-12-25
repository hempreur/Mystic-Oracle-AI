import inspect
from datetime import date

import pytest

from mystic_oracle.coeur.personne import REFLEXIONS, age, lire_date, profil, resonances, valider
from mystic_oracle.coeur.regles import NIVEAUX, rediger, repondre
from mystic_oracle.coeur.session import SessionTirage
from mystic_oracle.coeur.tirages import ErreurTirage
from mystic_oracle.ia.consignes import messages_discussion, messages_interpretation
from mystic_oracle.ia.verification import adresser, cartes_absentes

JOUR = date(2026, 12, 25)


def fiche(nom="Camille", naissance="14/07/85", pays="France"):
    return profil(valider(nom, naissance, pays, JOUR), JOUR)


@pytest.mark.parametrize("texte,attendu", [
    ("01/01/26", date(2026, 1, 1)), ("25/12/26", JOUR), ("26/12/26", date(1926, 12, 26)), ("14/07/85", date(1985, 7, 14)),
    ("14/07/1985", date(1985, 7, 14)), ("1.2.03", date(2003, 2, 1)), ("29/02/00", date(2000, 2, 29)), ("01-01-1926", date(1926, 1, 1))])
def test_formats_de_date(texte, attendu):
    assert lire_date(texte, JOUR) == attendu


@pytest.mark.parametrize("texte", ["", "14/07", "31/02/90", "14/07/2030", "01/01/1850", "14/13/90", "1/1/985", "abc"])
def test_dates_refusees(texte):
    with pytest.raises(ErreurTirage):
        lire_date(texte, JOUR)


def test_age_selon_l_anniversaire():
    ne = date(1990, 12, 25)
    assert [age(ne, date(2026, 12, j)) for j in (24, 25, 26)] == [35, 36, 36]
    assert age(date(2000, 2, 29), date(2026, 2, 28)) == 25
    assert fiche(naissance="01/01/26")["age_texte"] == "0 an"


def test_champs_obligatoires_et_nettoyes():
    for nom, pays in (("", "France"), ("  ", "France"), ("123", "France"), ("Ana", "")):
        with pytest.raises(ErreurTirage):
            valider(nom, "14/07/85", pays, JOUR)
    propre = valider("Ana\n\n## CARTES : <b>", "14/07/85", "Côte d'Ivoire", JOUR)
    assert propre["nom"] == "Ana CARTES : b" and propre["pays"] == "Côte d'Ivoire"


def test_reperes():
    p = fiche()
    assert (p["age"], p["etape"], p["signe"], p["saison_lame"], p["chemin_de_vie"]) == (41, "maturite", "Cancer", 24, 8)
    assert p["annee"] == 4  # 14/07/2026 : 1+4+0+7+2+0+2+6 = 22, ramené à 4
    assert fiche(naissance="25/12/90")["signe"] == "Capricorne" and fiche(naissance="25/12/90")["saison_lame"] == 41
    assert all("general" in r for r in REFLEXIONS.values())


def test_la_lecture_change_avec_la_personne(lire_tirage):
    numeros = [8, 24, 45, 51, 10]
    lectures = {}
    for cle, p in {"jeune": fiche("Léa", "03/05/04", "Maroc"), "agee": fiche("Jean", "03/05/45", "Italie"), "sans": None}.items():
        _, a = lire_tirage(numeros=numeros, personne=p)
        lectures[cle] = {n: rediger(a, n) for n in NIVEAUX}
        assert [c["numero"] for c in a["cartes"]] == numeros
    assert "Léa, à 22 ans" in lectures["jeune"]["rapide"] and "Jean, à 81 ans" in lectures["agee"]["rapide"]
    assert "Maroc" in lectures["jeune"]["standard"] and "Italie" in lectures["agee"]["standard"]
    assert lectures["jeune"]["standard"] != lectures["agee"]["standard"]
    assert "Votre profil" not in lectures["sans"]["standard"]


def test_resonances(lire_tirage):
    _, a = lire_tirage(numeros=[8, 24, 45, 51, 10], personne=fiche())
    textes = {r["nom"]: r["texte"] for r in a["resonances"]}
    assert "chemin de vie" in textes["L'Araignée"] and "saison de votre naissance" in textes["L'Été"]
    assert "plus jeune" in textes["La Jeune Fille"] and "France" in textes["Le Bateau"]
    assert resonances(fiche(naissance="01/01/80"), [{"numero": 60, "nom": "La Colombe", "titre": ""}]) == []


def test_consigne_personnalisee(lire_tirage, jeu):
    s, a = lire_tirage(numeros=[8, 24, 45, 51, 10], personne=fiche())
    systeme, demande = (m["content"] for m in messages_interpretation(a, "standard"))
    for attendu in ("Camille", "41 ans", "France", "## Votre profil dans ce tirage"):
        assert attendu in demande
    assert "chemin de vie" not in demande.replace("celui de votre chemin de vie", "")  # pas de nombre à interpréter librement
    assert "Vouvoie" in demande and "ni son genre" in systeme
    assert "Camille" in messages_discussion(a, "x", [], "Et pour moi ?", "standard")[0]["content"]
    assert "41 ans" in repondre(a, "Et par rapport à mon âge ?")
    assert not cartes_absentes(demande, jeu, {c.numero for c in s.tirees})


def test_personne_mineure(lire_tirage):
    _, a = lire_tirage(numeros=[15, 6, 1, 2, 3], personne=fiche("Tom", "01/06/12", "France"))
    texte = rediger(a, "expert") + messages_interpretation(a, "expert")[1]["content"]
    for interdit in ("désir", "attirance", "physique", "corps"):
        assert interdit not in texte.lower().replace("aucun contenu amoureux ou sexuel", ""), interdit
    assert "adulte de confiance" in texte
    assert all(c["domaine"] != "sentiments" for c in a["cartes"])


def test_le_tirage_ignore_le_profil():
    assert "personne" not in inspect.signature(SessionTirage.__init__).parameters


def test_nom_ajoute_si_le_modele_l_oublie():
    assert adresser("## Réponse\n\nUn bel élan.", "Léa") == "## Réponse\n\nLéa, un bel élan."
    assert adresser("## Réponse\nLéa, oui.", "Léa") == "## Réponse\nLéa, oui."


def test_enregistrement(maison):
    from mystic_oracle.stockage.base import Base
    b = Base(maison / "p.sqlite3")
    i = b.enregistrer_personne(valider("Unique-Zoé", "14/07/85", "France"))
    b.enregistrer_personne(valider("Zoé", "14/07/86", "France"), i)
    assert [(p["nom"], p["naissance"]) for p in b.personnes()] == [("Zoé", "1986-07-14")]
    b.supprimer_personne(i)
    assert b.personnes() == [] and "Zoé".encode() not in (maison / "p.sqlite3").read_bytes()
    b.fermer()

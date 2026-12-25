import zlib

import pytest

from mystic_oracle.coeur.contexte import analyser_question, carte_theme, recommander
from mystic_oracle.coeur.regles import NIVEAUX, rediger, repondre, sections_utiles
from mystic_oracle.ia.consignes import messages_interpretation
from mystic_oracle.ia.verification import cartes_absentes, corriger


@pytest.mark.parametrize("question,domaine", [
    ("Comment pourrait évoluer ma situation professionnelle dans les prochains mois ?", "travail"),
    ("Comment va évoluer ma vie sentimentale dans les prochains mois ?", "sentiments"),
    ("Vais-je pouvoir rembourser mes dettes ?", "finances"),
    ("Ma mère et mon frère vont-ils se parler à nouveau ?", "famille"),
    ("Puis-je faire confiance à mes amis ?", "relations"),
    ("Quel est le sens de ma vie ?", "spirituel"),
    ("Que me réserve la semaine ?", "general"),
])
def test_domaine(question, domaine):
    assert analyser_question(question).domaine == domaine


def test_forme_horizon_et_precautions():
    assert analyser_question("Est-ce que je vais réussir ?").forme == "fermee"
    assert analyser_question("Dois-je rester à Lyon ou partir à Nantes ?").forme == "choix"
    assert analyser_question("Et dans les prochains mois ?").horizon == "les prochains mois"
    assert "médical" in analyser_question("Suis-je enceinte ?").precautions[0]
    assert "pensées" in analyser_question("Que pense-t-il de moi ?").precautions[0]
    assert "financière" in analyser_question("Dois-je investir en bourse ?").precautions[0]
    assert analyser_question("Je n'ai plus envie de vivre").detresse
    assert not analyser_question("Comment en sortir grandi ?").detresse


def test_recommandations(catalogue):
    ids = lambda q: [r["id"] for r in recommander(analyser_question(q))]  # noqa: E731
    assert ids("Est-ce que je vais réussir ?")[0] == "oui_non"
    assert ids("Dois-je rester ou partir ?")[0] == "choix"
    assert ids("Vais-je faire une rencontre amoureuse ?")[:2] == ["oui_non", "rencontre"]
    assert ids("")[0] == "carte_du_jour"
    assert "croix" in ids("Comment va évoluer ma vie sentimentale dans les prochains mois ?")
    for q in ("", "travail", "couple", "argent", "famille", "projet", "ma personnalité", "aujourd'hui"):
        for i in ids(q):
            catalogue.obtenir(i)


def test_carte_theme(jeu):
    assert carte_theme(jeu, analyser_question("Aurai-je mon concours ?")) == 40
    assert carte_theme(jeu, analyser_question("Mon travail")) == 23


def test_meme_carte_lue_selon_domaine_et_emplacement(lire_tirage):
    numeros = [1, 2, 3, 4, 5]
    _, amour = lire_tirage(question="Mon couple va-t-il bien ?", numeros=numeros)
    _, travail = lire_tirage(question="Mon travail évolue-t-il ?", numeros=numeros)
    _, ailleurs = lire_tirage(question="Mon couple va-t-il bien ?", numeros=[2, 3, 4, 5, 1])
    texte = lambda a: next(c["texte"] for c in a["cartes"] if c["numero"] == 1)  # noqa: E731
    assert len({texte(amour), texte(travail), texte(ailleurs)}) == 3


def test_domaine_par_maison(lire_tirage, jeu):
    _, a = lire_tirage("astrologique", "Bilan", numeros=[*range(1, 14)])
    maison10 = next(c for c in a["cartes"] if c["position"] == 10)
    assert maison10["texte"] == jeu.carte(10)["interpretations"]["travail"]


def test_orientation_change_le_sens(lire_tirage):
    _, droit = lire_tirage("une_carte", numeros=[8])
    _, envers = lire_tirage("une_carte", numeros=[8], envers=[8])
    assert droit["cartes"][0]["polarite"] < 0 < envers["cartes"][0]["polarite"]
    assert "espoir" in envers["cartes"][0]["texte"]


def test_associations_modificateurs_et_tensions(lire_tirage):
    _, a = lire_tirage("lineaire_5", numeros=[6, 53, 60, 17, 8])
    paires = {tuple(sorted(x["cartes"])) for x in a["associations"]}
    assert {(6, 53), (53, 60), (6, 60), (8, 17)} <= paires
    araignee = next(c for c in a["cartes"] if c["numero"] == 8)
    assert araignee["polarite"] > araignee["base"]  # adoucie par L'Étoile
    assert any(set(t["cartes"]) == {6, 53} for t in a["tensions"])


def test_saisons_consecutives(lire_tirage):
    _, a = lire_tirage("trois_cartes", numeros=[3, 24, 1])
    assert any("six mois" in t for t in a["temporalite"])
    _, a = lire_tirage("trois_cartes", numeros=[3, 1, 24])
    assert not any("se suivent" in t for t in a["temporalite"])


@pytest.mark.parametrize("numeros,attendu", [
    ([1, 2, 8], "Plutôt oui"), ([8, 12, 1], "Plutôt non"), ([5, 7, 14], "Incertain"), ([1, 8, 5], "Incertain")])
def test_oui_non(lire_tirage, numeros, attendu):
    _, a = lire_tirage("oui_non", "Est-ce que ça marchera ?", numeros=numeros)
    assert a["oui_non"]["reponse"] == attendu
    assert attendu in rediger(a, "rapide")


def test_sections_adaptees(lire_tirage):
    _, jour = lire_tirage("carte_du_jour", numeros=[2])
    assert "evolution" not in sections_utiles(jour, "expert")
    assert "temporalite" not in sections_utiles(jour, "expert")
    _, croix = lire_tirage("croix", numeros=[6, 2, 3, 10, 12])
    assert {"evolution", "temporalite", "situation"} <= set(sections_utiles(croix, "expert"))


def test_lecture_locale_sans_carte_inventee(lire_tirage, jeu, catalogue):
    for methode in catalogue.livres:
        for niveau in NIVEAUX:
            s, a = lire_tirage(methode, graine=zlib.crc32((methode + niveau).encode()))
            texte = rediger(a, niveau)
            assert not cartes_absentes(texte, jeu, {c.numero for c in s.tirees}), (methode, niveau)
            assert "## Réponse à votre question" in texte and "None" not in texte
            for c in s.tirees:
                assert jeu.carte(c.numero)["nom"] in texte


def test_niveaux_croissants(lire_tirage):
    _, a = lire_tirage(numeros=[6, 2, 1, 10, 53])
    tailles = [len(rediger(a, n)) for n in ("rapide", "standard", "approfondie")]
    assert tailles == sorted(tailles) and len(set(tailles)) == 3


def test_questions_complementaires_locales(lire_tirage):
    _, a = lire_tirage(numeros=[6, 2, 1, 10, 53])
    assert "La Flûte Brisée" in repondre(a, "Quelle carte représente le principal obstacle ?")
    assert "Le Soleil" in repondre(a, "Quels éléments sont les plus favorables ?")
    assert "Les Deux Cœurs + La Flûte Brisée" in repondre(a, "Que signifie l'association Deux Cœurs et Flûte Brisée ?")
    assert "au hasard" in repondre(a, "Puis-je tirer une carte complémentaire ?")
    assert "Le Bateau" in repondre(a, "Parle-moi du bateau")
    assert len(repondre(a, "Peux-tu approfondir cette interprétation ?")) > 500


def test_consigne_ne_contient_que_les_cartes_tirees(lire_tirage, jeu):
    for graine in range(15):
        s, a = lire_tirage("methode_seize", graine=graine)
        contenu = messages_interpretation(a, "approfondie")[1]["content"]
        assert not cartes_absentes(contenu, jeu, {c.numero for c in s.tirees})
        assert a["question"] in contenu


def test_mises_en_forme_des_modeles(lire_tirage):
    """Formats réellement produits par Ministral 3 et Qwen 3."""
    from mystic_oracle.interface.lecture import decouper
    _, a = lire_tirage("trois_cartes", numeros=[27, 40, 26])
    # Titre personnalisé par Llama 3.1, et phrase en gras qui n'est pas un titre.
    assert [x["cle"] for x in decouper("## Réponse à votre question, Camille\nOui.\n**Synthèse finale, en un mot** : oui.", a["cartes"])] == ["reponse"]
    texte = ("**Réponse à votre question**\n\nUn parcours.\n\n---\n\n**Analyse individuelle**\n**L’Oiseau** (Passé) : un message.\n\n"
             "**Les Papiers** (Présent) : des démarches.\nSuite.\n\n*Le Désert* : un creux.\n\n---\n**Synthèse finale**\nFin.")
    lignes = decouper(texte, a["cartes"])
    assert [x["cle"] for x in lignes] == ["reponse", "cartes", "carte", "carte", "carte", "synthese"]
    assert [x["numero"] for x in lignes[2:5]] == [27, 40, 26]
    assert "Suite." in lignes[3]["texte"] and "---" not in str(lignes)


def test_verification(jeu):
    texte = "## Réponse\n**La Rose** apporte la paix. Le Serpent annonce une trahison. Gardez confiance.\n- La Colombe apaise."
    propre, alertes = corriger(texte, jeu, {2, 60})
    assert "Serpent" not in propre and "Gardez confiance" in propre and "La Rose" in propre
    assert "Le Serpent" in alertes[0]
    assert corriger("La rose est une fleur, l'argent aussi, un homme, l'été.", jeu, {1})[1] == []
    assert not cartes_absentes("L'Homme Âgé conseille.", jeu, {52})
    for ecriture in ("L’Homme Âgé conseille.", "**L’Homme âgé** conseille.", "l’Homme Âgé", "- **L'HOMME ÂGÉ** : appui"):
        assert corriger(ecriture, jeu, {52}) == (ecriture, []), ecriture
    assert 52 in cartes_absentes("L’Homme Âgé conseille.", jeu, {48})
    assert 47 not in cartes_absentes("La Femme Âgée veille.", jeu, {51})
    assert 48 in cartes_absentes("L'Homme Âgé conseille, L'Homme agit.", jeu, {52})
    assert 6 in cartes_absentes("Le message des Deux Cœurs.", jeu, {1})
    assert corriger("Il est certain que vous réussirez.", jeu, {1})[1]

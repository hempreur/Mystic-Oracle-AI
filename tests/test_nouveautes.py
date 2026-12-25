"""Version 1.2 : fiches, suivi, tirage à deux, styles, carte du jour, rappel, sons et mises à jour."""

import json
import re
import sqlite3
import wave
from datetime import date
from xml.dom import minidom

import pytest

from mystic_oracle.chemins import RESSOURCES
from mystic_oracle.coeur.cartes import Bibliotheque
from mystic_oracle.coeur.contexte import analyser_question, carte_theme
from mystic_oracle.coeur.personne import profil, valider, valider_fiche
from mystic_oracle.coeur.regles import analyser, rediger, repondre
from mystic_oracle.coeur.session import SessionTirage
from mystic_oracle.coeur.suivi import comparer, duree, recurrences
from mystic_oracle.coeur.tirages import CatalogueTirages, ErreurTirage, nommer, preparer
from mystic_oracle.ia.consignes import STYLES, messages_discussion, messages_interpretation
from mystic_oracle.stockage.base import Base
from mystic_oracle.systeme import mises_a_jour, rappel


@pytest.fixture
def cat(tmp_path):
    return Bibliotheque(tmp_path).jeux["oracle61"], CatalogueTirages(tmp_path)


def personne(nom="Nora", naissance="14/07/1985", **fiche):
    return profil({**valider(nom, naissance, "Maroc"), "id": 1, "fiche": valider_fiche(fiche)})


def tirage(jeu, methode, question="", qui=None, duo=None, cartes=(), **options):
    s = SessionTirage(jeu, methode, "jamais", None)
    s.paquet = [*cartes, *(n for n in s.paquet if n not in cartes)]
    while not s.complet:
        s.choisir(0)
    return s, analyser(jeu, methode, s.tirees, analyser_question(question), qui, duo, **options)


def test_regles_corrigees_par_les_nouvelles_sources(cat):
    jeu, catalogue = cat
    sante = analyser_question("Comment va évoluer ma santé ?")
    assert carte_theme(jeu, sante) == 39 and "avis médical" in sante.precautions[0]
    assert carte_theme(jeu, analyser_question("Vais-je changer de travail ?")) == 23
    assert preparer(catalogue.obtenir("prenom"), "Nora")["recouvrements"] == 2
    assert preparer(catalogue.obtenir("prenom"), "Jean-Pierre")["recouvrements"] == 1
    assert len(preparer(catalogue.obtenir("personnalite_7"))["positions"]) == 7
    _, a = tirage(jeu, preparer(catalogue.obtenir("sept_cartes") if "sept_cartes" in {t["id"] for t in catalogue.tous()}
                                else catalogue.obtenir("personnalite_7")), cartes=(3, 17, 24))
    assert any("entre" in t and "S1" in t for t in a["temporalite"])


def test_recouvrement_complet_du_prenom(cat):
    jeu, catalogue = cat
    s, _ = tirage(jeu, preparer(catalogue.obtenir("prenom"), "Léa"))
    s.recouvrir_tout()
    s.recouvrir_tout()
    assert len(s.tirees) == 9 == len({c.numero for c in s.tirees})
    with pytest.raises(ErreurTirage):
        s.recouvrir_tout()


def test_fiche_facultative_et_champs_prives(cat):
    jeu, catalogue = cat
    qui = personne(type="client", accord="feminin", situation="couple", activite="infirmière", residence="France",
                   telephone="0611223344", courriel="nora@exemple.fr", notes="Secret de Nora")
    assert not {"telephone", "courriel", "notes"} & set(qui)
    _, a = tirage(jeu, preparer(catalogue.obtenir("croix")), "Et mon travail ?", qui)
    prompt = json.dumps(messages_interpretation(a, "standard"), ensure_ascii=False)
    assert "infirmière" in prompt and "vit actuellement : France" in prompt and "Accorde au féminin" in prompt
    for prive in ("0611223344", "nora@exemple.fr", "Secret"):
        assert prive not in prompt and prive not in json.dumps(a, ensure_ascii=False)
    assert personne("Tom", "01/01/2015", situation="couple")["situation"] == ""  # sans objet pour un enfant
    assert valider_fiche({"accord": "inconnu"})["accord"] == ""
    with pytest.raises(ErreurTirage):
        valider_fiche({"courriel": "nora"})


def test_les_styles_changent_la_consigne_pas_les_cartes(cat):
    jeu, catalogue = cat
    _, a = tirage(jeu, preparer(catalogue.obtenir("croix")), qui=personne())
    prompts = {s: messages_interpretation(a, "standard", s)[-1]["content"] for s in STYLES}
    assert len(set(prompts.values())) == len(STYLES)
    assert STYLES["direct"][1] in messages_discussion(a, "lecture", [], "Pourquoi ?", "standard", "direct")[0]["content"] + \
        messages_discussion(a, "lecture", [], "Pourquoi ?", "standard", "direct")[-1]["content"]
    for texte in prompts.values():
        assert all(c["nom"] in texte for c in a["cartes"])


def test_tirage_a_deux(cat):
    jeu, catalogue = cat
    a, b = personne(), profil({**valider("Léo", "01/02/2014", "France"), "id": 2, "fiche": {}})
    methode = nommer(preparer(catalogue.obtenir("lien")), "Nora", "Léo")
    assert "{" not in json.dumps([p["titre"] for p in methode["positions"]]) and methode["positions"][0]["titre"] == "Nora"
    _, x = tirage(jeu, methode, "", a, b, cartes=(b["chemin_de_vie"], 6, 15))
    texte, prompt = rediger(x, "standard"), json.dumps(messages_interpretation(x, "standard"), ensure_ascii=False)
    assert "## Vos deux profils" in texte and "Léo" in texte and "ce que Léo pense" in texte
    assert "son chemin de vie" in texte
    assert "SECONDE PERSONNE" in prompt and "MINEURE" in prompt and "jamais ce que" in prompt


def test_suivi_dans_le_temps(cat):
    jeu, catalogue = cat
    croix = preparer(catalogue.obtenir("croix"))
    _, avant = tirage(jeu, croix, "Mon travail ?", personne(), cartes=(1, 2, 3, 4, 5))
    _, apres = tirage(jeu, croix, "Mon travail ?", personne(), cartes=(1, 10, 2, 11, 12))
    s = comparer(avant, apres, "2026-01-01T10:00:00", "2026-02-05T10:00:00")
    assert [(c["numero"], c["deplacee"]) for c in s["communes"]] == [(1, False), (2, True)]
    assert len(s["nouvelles"]) == len(s["disparues"]) == 3 and s["delai"] == "5 semaines plus tard"
    apres["suivi"] = s
    texte = rediger(apres, "standard")
    assert "## Depuis votre dernier tirage" in texte and "son message insiste" in texte
    assert "5 semaines" in repondre(apres, "Qu'est-ce qui change depuis mon dernier tirage ?", "standard")
    assert "SUIVI" in messages_interpretation(apres, "standard")[-1]["content"]
    assert duree("2026-01-01T10:00:00", "2026-01-01T12:00:00") == "le même jour"
    retours = recurrences([avant, apres, avant], 3)
    assert {r["numero"] for r in retours} == {1, 2} and retours[0]["hasard"] == 0.2


def test_base_1_1_mise_a_niveau_sans_perte(tmp_path):
    base = Base(tmp_path / "b.sqlite3")
    qui = base.enregistrer_personne({"nom": "Nora", "naissance": "1985-07-14", "pays": "Maroc"})
    commun = {"question": "Q", "domaine": "travail", "methode_id": "croix", "methode_nom": "Croix", "jeu": "oracle61", "mode": "main",
              "niveau": "standard", "tirees": [], "methode": {}, "interpretation": ""}
    a = base.ajouter({**commun, "analyse": {"cartes": [], "personne": {"id": qui, "nom": "Nora"}}})
    b = base.ajouter({**commun, "analyse": {"cartes": [], "personne": {"id": 99, "nom": "Autre"}}})
    base.fermer()
    cx = sqlite3.connect(tmp_path / "b.sqlite3")  # retour au schéma de la version 1.1
    for ordre in ("ALTER TABLE personnes DROP COLUMN fiche", "ALTER TABLE consultations DROP COLUMN personne_id",
                  "ALTER TABLE consultations DROP COLUMN suite_de", "DROP TABLE cartes_du_jour"):
        cx.execute(ordre)
    cx.commit()
    cx.close()
    base = Base(tmp_path / "b.sqlite3")
    assert base.lire(a)["personne_id"] == qui and base.lire(b)["personne_id"] is None
    assert base.personnes()[0]["fiche"] == {} and [c["id"] for c in base.lister(personne=qui)] == [a]
    base.noter_carte_du_jour("2026-01-01", qui, "oracle61", 5, False)
    base.noter_carte_du_jour("2026-01-01", qui, "oracle61", 9, False)
    assert base.carte_du_jour("2026-01-01", qui)["numero"] == 5  # la première carte est conservée
    base.supprimer_personne(qui, True)
    assert base.lire(a) is None and base.lire(b) and base.carte_du_jour("2026-01-01", qui) is None
    base.fermer()


def test_ecriture_sans_attendre_le_disque_et_restauration(tmp_path):
    from mystic_oracle.stockage.sauvegarde import NOM_BASE, restaurer, sauvegarder
    base = Base(tmp_path / NOM_BASE)
    assert base.cx.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    base.enregistrer_personne({"nom": "Nora", "naissance": "1985-07-14", "pays": "Maroc"})
    sauvegarder(tmp_path, tmp_path / "s.zip")  # base ouverte : la sauvegarde contient aussi le journal en attente
    base.enregistrer_personne({"nom": "Paul", "naissance": "1985-07-14", "pays": "Maroc"})
    base.fermer()
    restaurer(tmp_path / "s.zip", tmp_path)
    base = Base(tmp_path / NOM_BASE)
    assert [p["nom"] for p in base.personnes()] == ["Nora"]
    base.fermer()


def test_mise_a_jour(monkeypatch):
    import io
    import urllib.error
    import urllib.request
    vues = []

    def ouvrir(requete, timeout):
        vues.append(requete)
        return io.BytesIO(json.dumps({"tag_name": "v1.10.0"}).encode())
    monkeypatch.setattr(urllib.request, "urlopen", ouvrir)
    assert mises_a_jour.verifier("1.9.3")["nouvelle"] and not mises_a_jour.verifier("1.10")["nouvelle"]
    assert vues[0].full_url == mises_a_jour.ADRESSE and vues[0].data is None

    def refuser(requete, timeout):
        raise urllib.error.HTTPError(requete.full_url, 404, "", {}, None)
    monkeypatch.setattr(urllib.request, "urlopen", refuser)
    with pytest.raises(mises_a_jour.ErreurMiseAJour, match="Aucune version"):
        mises_a_jour.verifier("1.2.0")


def test_rappel():
    xml = rappel.xml_tache("07:05")
    assert "T07:05:00" in xml and "--rappel" in xml and "<StartWhenAvailable>true" in xml
    assert minidom.parseString(xml.split("?>", 1)[1])
    for heure in ("7h05", "24:00", "12:60", ""):
        with pytest.raises(rappel.ErreurRappel):
            rappel.xml_tache(heure)


@pytest.mark.skipif(not rappel.disponible(), reason="Planificateur de tâches de Windows")
def test_rappel_dans_windows():
    nom = "Mystic Oracle AI - essai automatique"
    rappel.activer("06:15", nom)
    assert rappel.existe(nom)
    rappel.desactiver(nom)
    assert not rappel.existe(nom)


def test_sons_lisibles_et_boucles_sans_raccord():
    import numpy as np

    from mystic_oracle.interface.ambiance import AMBIANCES, EFFETS
    for nom in (*EFFETS, *(a for a in AMBIANCES if a != "aucune")):
        with wave.open(str(RESSOURCES / "sons" / f"{nom}.wav")) as f:
            x = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float)
        assert 5000 < np.abs(x).max() < 20000
        if nom in AMBIANCES:  # le saut entre la fin et le début reste de l'ordre des variations internes
            assert abs(x[0] - x[-1]) <= np.abs(np.diff(x)).max()


def test_saisons():
    from mystic_oracle.interface.ambiance import saison
    assert [saison(date(2026, *j)) for j in ((1, 5), (3, 20), (7, 14), (10, 31), (12, 25))] == ["hiver", "printemps", "ete", "automne", "hiver"]


def test_interface_ne_propose_pas_de_mot_de_passe_ni_de_lecture_vocale():
    qml = "".join(f.read_text("utf-8") for f in (RESSOURCES.parent / "interface/qml").rglob("*.qml"))
    assert not re.search(r"mot de passe|lire à voix haute", qml, re.I)


def test_taches_de_fond_sans_recepteur_cache():
    """Aucun objet enfant ne doit être créé par les rappels : leur destruction plantait sous Windows."""
    from PySide6.QtCore import QObject
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtTest import QTest

    from mystic_oracle.interface.outils_qt import Tache
    app, parent, recus = QGuiApplication.instance() or QGuiApplication([]), QObject(), []

    def echouer(_):
        raise ValueError("raté")
    taches = [Tache(parent, lambda dire: dire(1) or "fini", lambda v: recus.append(v), lambda v: recus.append(v)),
              Tache(parent, echouer, echouee=lambda e: recus.append(str(e)))]
    assert all(not t.children() for t in taches)
    for t in taches:
        t.lancer()
    del taches, t
    for _ in range(200):
        QTest.qWait(10)
        if len(recus) == 3 and not parent.children():
            break
    assert app and recus[0:1] and sorted(map(str, recus)) == ["1", "fini", "raté"] and not parent.children()


def test_parcours_dans_les_ponts(maison, monkeypatch):
    """Fiche client, suite d'un tirage, tirage à deux, carte du jour et suppression, à travers les objets de l'interface."""
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtTest import QTest

    from mystic_oracle.interface.consultation_qt import Consultation
    from mystic_oracle.interface.donnees_qt import Donnees
    from mystic_oracle.interface.ia_qt import GestionIA
    app = QGuiApplication.instance() or QGuiApplication([])
    d = Donnees(maison)
    d.regler("animations", False)
    d.regler("port_ollama", 1)
    c = Consultation(d, GestionIA(d))

    def lire():
        c.session.completer()
        c.interpreter()
        assert c.aUneLecture
        return c.identifiant
    nora = {"nom": "Nora", "date": "14/07/1985", "pays": "Maroc", "type": "client", "notes": "À garder pour moi", "telephone": "06"}
    assert d.enregistrerFiche(0, nora, True, False) and d.personne == {}  # créer une fiche ne change pas la personne active
    qui = d.personnes[0]["id"]
    assert not d.enregistrerFiche(0, {**nora, "courriel": "x"}, True, False)
    d.choisirPersonne(qui)
    assert d.enregistrerPersonne(qui, "Nora B.", "14/07/1985", "Maroc", True) and d.fiche(qui)["notes"] == "À garder pour moi"
    c.poserQuestion("Vais-je changer de travail ?")
    premier = lire()
    assert "garder pour moi" not in json.dumps(d.base.lire(premier), ensure_ascii=False)
    assert c.reprendre(premier) and c.question == "Vais-je changer de travail ?" and c.suite["id"] == premier
    c.choisirMethode("oui_non")  # changer de méthode garde le lien, changer de question le rompt
    second = lire()
    assert d.consultation(second)["suivi"]["id"] == premier and "## Depuis votre dernier tirage" in c._texte
    assert d.suiviPersonne(qui)["nombre"] == 2
    c.reprendre(second)
    c.poserQuestion("Et ma santé ?")
    assert not c.suite
    # Une carte du tirage précédent n'est tolérée que dans la rubrique de comparaison.
    c.reprendre(premier)
    c.session.completer()
    c._analyser()
    anciennes = {x["numero"] for x in d.base.lire(premier)["analyse"]["cartes"]} - {x.numero for x in c.session.tirees}
    nom = d.jeu.carte(min(anciennes))["nom"]
    texte, alertes = c._controler(f"## Synthèse finale\n{nom} vous aide. Avancez.\n\n## Depuis votre dernier tirage\n{nom} a disparu.")
    assert texte.count(nom) == 1 and f"{nom} a disparu" in texte and len(alertes) == 1
    # L'IA ne peut pas faire revenir une carte qui n'est pas commune aux deux tirages.
    c.analyse["suivi"]["communes"], c._moteur = [], "IA"
    presente = d.jeu.carte(c.session.tirees[0].numero)["nom"]
    texte, alertes = c._controler(f"## Depuis votre dernier tirage\n{presente} revient avec force. {presente} apparaît. Le ton change.")
    assert "revient avec force" not in texte and f"{presente} apparaît. Le ton change." in texte and "deux tirages : aucune" in texte
    assert any("récurrente" in a for a in alertes)
    # Tirage à deux
    c.nouveau()
    c.choisirMethode("lien")
    assert c.methode["erreur"] and not c.tirage["pret"]
    d.enregistrerFiche(0, {"nom": "Léo", "date": "01/02/2014", "pays": "France"}, True, False)
    leo = next(p["id"] for p in d.personnes if p["nom"] == "Léo")
    c.choisirPartenaire(leo)
    duo = lire()
    assert "## Vos deux profils" in c._texte and "Léo" in d.consultation(duo)["personne"]
    c.choisirMethode("couple")
    assert "mineure" in c.methode["erreur"]
    # Carte du jour : une seule par jour et par personne
    une = d.tirerCarteDuJour()
    assert une["nom"] and d.tirerCarteDuJour()["numero"] == une["numero"] and d.calendrier(0)["nombre"] == 1
    d.choisirPersonne(leo)
    assert d.carteDuJour("") == {}
    # Export et suppression d'une fiche
    d.exporterFiche(qui, str(maison / "nora.txt"))
    contenu = (maison / "nora.txt").read_text("utf-8-sig")
    assert "À garder pour moi" in contenu and "Vais-je changer de travail ?" in contenu and "CARTES DU JOUR" in contenu
    d.supprimerFiche(qui, True)
    assert d.consultations("", False) == [] and [p["nom"] for p in d.personnes] == ["Léo"]
    # Recherche de mise à jour
    monkeypatch.setattr(mises_a_jour, "verifier", lambda v: {"nouvelle": True, "version": "9.0.0", "page": "", "texte": "La version 9.0.0 est disponible."})
    d.chercherMiseAJour()
    for _ in range(100):
        app.processEvents()
        if d.miseAJour["etat"] == "fait":
            break
        QTest.qWait(20)
    assert d.miseAJour["nouvelle"]
    d.base.fermer()

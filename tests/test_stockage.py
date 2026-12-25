import json
import shutil
import zipfile

import pytest

from mystic_oracle.coeur.cartes import Bibliotheque, ErreurJeu
from mystic_oracle.stockage.base import Base
from mystic_oracle.stockage.export import en_texte, markdown_en_html
from mystic_oracle.stockage.sauvegarde import NOM_BASE, ErreurSauvegarde, restaurer, sauvegarder


@pytest.fixture
def base(maison):
    b = Base(maison / NOM_BASE)
    yield b
    b.fermer()


@pytest.fixture
def consultation(lire_tirage):
    s, a = lire_tirage()
    return {"question": "Une question très privée", "domaine": a["domaine"], "methode_id": "croix", "methode_nom": "Tirage en croix",
            "jeu": "oracle61", "mode": "main", "methode": s.methode, "tirees": [c.en_dict() for c in s.tirees], "analyse": a,
            "interpretation": "## Réponse à votre question\n**Le Soleil** éclaire.", "niveau": "standard", "moteur": "Règles locales"}


def test_cycle_complet(base, consultation):
    i = base.ajouter(consultation)
    lue = base.lire(i)
    assert lue["tirees"] == consultation["tirees"] and lue["analyse"]["cartes"][0]["nom"]
    base.modifier(i, notes="à relire 100%", favori=1, echanges=[{"role": "user", "texte": "?"}])
    assert base.lister("100%")[0]["id"] == i and base.lister("100_") == []
    assert base.lister("", favoris=True)[0]["nombre"] == 5
    assert base.statistiques()["cartes_tirees"] == 5
    with pytest.raises(ValueError):
        base.modifier(i, question="autre")


def test_suppression_definitive(base, consultation, maison):
    i = base.ajouter(consultation)
    page = base.ecrire_journal("Titre", "Texte", consultation=i)


    def traces():  # la base et son journal
        return any("très privée".encode() in f.read_bytes() for f in maison.glob(NOM_BASE + "*"))
    assert traces()
    base.supprimer(i)
    assert base.lire(i) is None
    assert not traces()
    qui = base.enregistrer_personne({"nom": "très privée", "naissance": "1985-07-14", "pays": "Maroc"})
    assert traces()
    base.supprimer_personne(qui, True)
    assert not traces()
    assert base.lire_journal()[0]["id"] == page and base.lire_journal()[0]["consultation"] is None


def test_reglages(maison, base):
    base.regler("transparence", 0.7)
    assert base.reglages()["transparence"] == 0.7 and base.reglages()["historique"] is True
    with pytest.raises(KeyError):
        base.regler("inconnu", 1)


def test_sauvegarde_et_restauration(maison, base, consultation, tmp_path):
    base.ajouter(consultation)
    (maison / "tirages_perso.json").write_text('{"tirages": []}')
    archive = tmp_path / "s.zip"
    sauvegarder(maison, archive)
    base.tout_supprimer()
    base.fermer()
    restaurer(archive, maison)
    assert Base(maison / NOM_BASE).lister()[0]["question"] == consultation["question"]


def test_restauration_refusee_sans_perte(maison, base, consultation, tmp_path):
    base.ajouter(consultation)
    base.fermer()
    avant = (maison / NOM_BASE).read_bytes()
    faux = tmp_path / "faux.zip"
    faux.write_bytes(b"pas une archive")
    piege = tmp_path / "piege.zip"
    with zipfile.ZipFile(piege, "w") as z:
        z.writestr("manifeste.json", '{"application": "mystic-oracle-ai"}')
        z.writestr("jeux/../../dehors.txt", "x")
    for archive in (faux, piege):
        with pytest.raises(ErreurSauvegarde):
            restaurer(archive, maison)
    assert (maison / NOM_BASE).read_bytes() == avant and not (tmp_path.parent / "dehors.txt").exists()


def test_personnalisation_reversible(maison, bibliotheque):
    origine = bibliotheque.jeux["oracle61"].carte(1)["conseil"]
    bibliotheque.modifier("oracle61", 1, "conseil", "Mon conseil")
    bibliotheque.modifier("oracle61", 1, "interpretations.travail", "Mon travail")
    relue = Bibliotheque(maison).jeux["oracle61"].carte(1)
    assert relue["conseil"] == "Mon conseil" and relue["interpretations"]["travail"] == "Mon travail"
    bibliotheque.retablir("oracle61", 1)
    assert Bibliotheque(maison).jeux["oracle61"].carte(1)["conseil"] == origine
    with pytest.raises(ErreurJeu):
        bibliotheque.modifier("oracle61", 1, "numero", 5)


def test_export_import_de_jeu(maison, bibliotheque, tmp_path):
    archive = tmp_path / "jeu.zip"
    bibliotheque.exporter("oracle61", archive)
    identifiant = bibliotheque.importer(archive)
    jeu = bibliotheque.jeux[identifiant]
    assert len(jeu) == 61 and jeu.image(7) and jeu.paires
    bibliotheque.supprimer(identifiant)
    assert identifiant not in bibliotheque.jeux
    with pytest.raises(ErreurJeu):
        bibliotheque.supprimer("oracle61")


def test_jeu_personnel_minimal_et_archives_invalides(bibliotheque, tmp_path):
    def archive(contenu, extra=None):
        f = tmp_path / "a.zip"
        with zipfile.ZipFile(f, "w") as z:
            z.writestr("deck.json", json.dumps(contenu))
            for n, c in (extra or {}).items():
                z.writestr(n, c)
        return f
    bon = {"id": "mini", "nom": "Mini", "cartes": [{"numero": i, "nom": f"Carte {i}"} for i in range(1, 11)]}
    assert bibliotheque.importer(archive(bon)) == "mini"
    assert bibliotheque.jeux["mini"].image(1) is None
    for mauvais in ({"id": "x", "cartes": []}, {"id": "../x", "cartes": bon["cartes"]},
                    {"id": "x", "cartes": [{"numero": 1, "nom": "A"}, {"numero": 1, "nom": "B"}]}):
        with pytest.raises(ErreurJeu):
            bibliotheque.importer(archive(mauvais))
    with pytest.raises(ErreurJeu, match="interdit"):
        bibliotheque.importer(archive({**bon, "id": "piege"}, {"../dehors.png": "x"}))
    assert "piege" not in bibliotheque.jeux and not list(bibliotheque.dossier.glob(".import*"))


def test_texte_exporte_et_html(consultation, base):
    c = base.lire(base.ajouter(consultation))
    texte = en_texte(c)
    assert "RÉPONSE À VOTRE QUESTION" in texte and "**" not in texte and c["question"] in texte
    assert markdown_en_html("<script>x</script>\n- **a**") == "<p>&lt;script&gt;x&lt;/script&gt;</p>\n<ul>\n<li><b>a</b></li>\n</ul>"


def test_base_trop_recente(maison, base, tmp_path):
    base.cx.execute("PRAGMA user_version = 99")
    base.cx.commit()
    base.fermer()  # range le journal dans la base
    copie = tmp_path / "copie.sqlite3"
    shutil.copy(maison / NOM_BASE, copie)
    with pytest.raises(RuntimeError, match="plus récente"):
        Base(copie)

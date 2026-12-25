"""Contrôle de bout en bout de l'application installée : « MysticOracleAI.exe --autotest dossier ».

Il pilote la vraie interface dans un dossier de données temporaire, écrit un rapport JSON et des captures,
et renvoie 0 si tout est correct. Avec MYSTIC_AUTOTEST_MODELE, il contrôle aussi l'IA locale.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from datetime import date
from pathlib import Path


def executer(sortie: Path | None) -> int:
    sortie = Path(sortie or tempfile.mkdtemp(prefix="mystic-autotest-"))
    sortie.mkdir(parents=True, exist_ok=True)
    donnees = Path(tempfile.mkdtemp(prefix="mystic-donnees-"))
    os.environ["MYSTIC_ORACLE_HOME"] = str(donnees)
    rapport: dict = {"etapes": {}, "reussi": False}
    try:
        _parcours(rapport, sortie, donnees)
        rapport["reussi"] = all(v is True for v in rapport["etapes"].values())
    except Exception:  # noqa: BLE001 - le rapport doit exister même en cas d'échec
        rapport["erreur"] = traceback.format_exc()
    (sortie / "rapport.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(donnees, ignore_errors=True)
    return 0 if rapport["reussi"] else 1


def _parcours(rapport: dict, sortie: Path, dossier: Path) -> None:
    from PySide6.QtCore import QMetaObject, QUrl
    from PySide6.QtQuick import QQuickItem

    from . import __version__
    from .application import AVERTISSEMENTS_QT, Application, prioriser_interface
    from .ia.verification import cartes_absentes
    from .interface.consultation_qt import SANS_IA

    etapes = rapport["etapes"]
    rapport["version"] = __version__
    prioriser_interface()
    app = Application(["autotest"])
    rapport["messages"] = []
    app.consultation.message.connect(lambda texte, genre: rapport["messages"].append(texte))
    fenetre, c, d = app.fenetre, app.consultation, app.donnees

    def attendre(condition, delai=10.0) -> bool:
        fin = time.monotonic() + delai
        while time.monotonic() < fin:
            app.qt.processEvents()
            if condition():
                return True
            time.sleep(0.01)
        return False

    def patienter(secondes):
        attendre(lambda: False, secondes)

    def trouver(nom: str) -> QQuickItem:
        pile = [fenetre.contentItem()]
        while pile:
            element = pile.pop()
            if element.metaObject().className().startswith(nom):
                return element
            pile.extend(element.childItems())
        raise LookupError(nom)

    def capturer(nom: str) -> bool:
        patienter(0.6)
        return fenetre.grabWindow().save(str(sortie / f"{nom}.png"))

    patienter(0.8)
    etapes["interface_chargee"] = capturer("01-accueil")
    etapes["61_cartes_illustrees"] = len(d.cartes) == 61 and all(x["image"] for x in d.cartes)
    etapes["base_vide_au_premier_lancement"] = d.consultations("", False) == []

    d.regler("utiliser_ia", False)
    fenetre.setProperty("pageActive", "tirage")
    demandes = []
    c.personneRequise.connect(lambda: demandes.append(1))
    etapes["profil_exige_avant_le_tirage"] = not c.choisir(0) and bool(demandes) and not c.tirage["cartes"]
    capturer("02-profil")
    annee = date.today().year - 34
    etapes["profil_enregistre"] = d.enregistrerPersonne(0, "Camille", f"01/01/{annee % 100:02d}", "France", True)
    etapes["age_calcule"] = d.personne["age"] == 34
    trouver("PageTirage")  # la page est prête ; on referme le formulaire ouvert par la demande
    _fermer_popups(fenetre)
    c.poserQuestion("Comment pourrait évoluer ma situation professionnelle dans les prochains mois ?")
    etapes["domaine_reconnu"] = c.contexte["domaine"] == "Travail"
    capturer("02-eventail")
    c.melanger()
    c.couper()
    for rang in (12, 40, 3, 25, 8):
        c.choisir(rang)
    numeros = [x["numero"] for x in c.tirage["cartes"]]
    etapes["cinq_cartes_sans_doublon"] = len(set(numeros)) == 5 and c.tirage["complet"]
    plateau = trouver("Plateau")
    patienter(0.8)
    QMetaObject.invokeMethod(plateau, "retourner")
    etapes["cartes_retournees"] = attendre(lambda: plateau.property("toutesVisibles"))
    c.interpreter()
    etapes["lecture_locale"] = attendre(lambda: c.etat == "repos" and c.aUneLecture) and c.moteur == SANS_IA
    etapes["lecture_personnalisee"] = "Camille, à 34 ans" in c._texte and "## Votre profil dans ce tirage" in c._texte
    etapes["aucune_carte_inventee"] = not cartes_absentes(c._texte, d.jeu, set(numeros))
    capturer("03-lecture")
    c.ajouterCarte(3, "complementaire", 0, False)
    c.demander("Quelle carte représente le principal obstacle ?")
    etapes["discussion"] = len(c.echanges) == 3 and bool(c.echanges[-1]["texte"])
    capturer("04-complement")

    identifiant = c.identifiant
    etapes["historique"] = len(d.consultations("professionnelle", False)) == 1
    for genre in ("txt", "pdf"):
        cible = sortie / f"consultation.{genre}"
        d.exporter(identifiant, genre, QUrl.fromLocalFile(str(cible)).toString())
        etapes[f"export_{genre}"] = cible.exists() and cible.stat().st_size > 1000
    archive = sortie / "sauvegarde.zip"
    d.sauvegarder(str(archive))
    d.supprimerConsultation(identifiant)
    vide = d.consultations("", False) == []
    d.restaurer(str(archive))
    etapes["suppression_puis_restauration"] = vide and len(d.consultations("", False)) == 1
    etapes["reouverture"] = c.rouvrir(identifiant) and len(c.tirage["cartes"]) == 6

    fiche = {"nom": "Léo", "date": "01/02/1990", "pays": "France", "type": "client", "activite": "libraire", "telephone": "0600000000"}
    etapes["fiche_client"] = d.enregistrerFiche(0, fiche, True, False) and len(d.personnes) == 2
    leo = next(p["id"] for p in d.personnes if p["nom"] == "Léo")
    etapes["reprise"] = c.reprendre(identifiant) and c.suite["id"] == identifiant
    c.session.completer()
    c.interpreter()
    attendre(lambda: c.etat == "repos" and c.aUneLecture)
    etapes["suivi_dans_le_temps"] = "## Depuis votre dernier tirage" in c._texte
    c.choisirMethode("lien")
    c.choisirPartenaire(leo)
    c.session.completer()
    c.interpreter()
    attendre(lambda: c.etat == "repos" and c.aUneLecture)
    etapes["tirage_a_deux"] = "## Vos deux profils" in c._texte and "Léo" in c._texte
    capturer("05-tirage-a-deux")
    jour = d.tirerCarteDuJour()
    etapes["carte_du_jour"] = bool(jour.get("nom")) and d.tirerCarteDuJour()["numero"] == jour["numero"]
    etapes.update(_services(rapport, app, attendre))

    for page in ("jour", "clients", "bibliotheque", "historique", "journal", "statistiques", "parametres"):
        fenetre.setProperty("pageActive", page)
        capturer(f"05-{page}")

    modele = os.environ.get("MYSTIC_AUTOTEST_MODELE")
    if modele:
        etapes.update(_avec_ia(rapport, app, modele, attendre, capturer, cartes_absentes))
    rapport["materiel"] = app.ia.infosMateriel
    rapport["avertissements_qml"] = [a for a in AVERTISSEMENTS_QT if ".qml" in a]
    etapes["aucune_erreur_qml"] = not rapport["avertissements_qml"]
    app.fermer()
    app.donnees.base.fermer()
    app.moteur.deleteLater()
    app.qt.processEvents()


def _services(rapport: dict, app, attendre) -> dict:
    """Instance unique, rappel de Windows et module audio."""
    from .application import _instance_unique
    from .systeme import rappel
    etapes = {}
    verrou = _instance_unique()  # comme au démarrage normal
    app.ecouter()
    app.fenetre.setProperty("pageActive", "accueil")
    lanceur = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "mystic_oracle"]
    second = subprocess.Popen([*lanceur, "--page", "jour"])
    etapes["second_lancement"] = attendre(lambda: app.fenetre.property("pageActive") == "jour", 30)
    attendre(lambda: second.poll() is not None, 10)
    rapport["canal_local"] = {"verrou": verrou is not None, "ecoute": app.guichet.serveur.isListening(),
                              "erreur": app.guichet.serveur.errorString(), "code": second.poll()}
    if second.poll() is None:
        second.kill()
        etapes["second_lancement"] = False
    if rappel.disponible():
        nom = "Mystic Oracle AI - controle"
        rappel.activer("05:45", nom)
        cree = rappel.existe(nom)
        rappel.desactiver(nom)
        etapes["rappel_windows"] = cree and not rappel.existe(nom)
    rapport["sortie_audio"] = app.ambiance.sortieAudio
    try:
        from PySide6.QtMultimedia import QSoundEffect
        etapes["module_audio"] = True
        sons = [app.ambiance._charger(n) for n in ("pose", "retourne", "melange", "nuit", "harpe", "pluie", "feu")]
        prets = attendre(lambda: all(s.status() == QSoundEffect.Status.Ready for s in sons), 10 if app.ambiance.sortieAudio else 1)
        if app.ambiance.sortieAudio:  # sans carte son, Qt refuse de charger les effets
            etapes["sons_charges"] = prets
        rapport["etat_sons"] = [s.status().name for s in sons]
    except ImportError:
        etapes["module_audio"] = False
    return etapes


def _fermer_popups(fenetre) -> None:
    from PySide6.QtCore import QMetaObject, QObject
    for objet in fenetre.findChildren(QObject):
        if objet.metaObject().className().startswith("FormulairePersonne"):
            QMetaObject.invokeMethod(objet, "close")


def _avec_ia(rapport, app, modele, attendre, capturer, cartes_absentes) -> dict:
    c, d, etapes = app.consultation, app.donnees, {}
    d.regler("utiliser_ia", True)
    d.regler("niveau", "standard")
    d.regler("style", os.environ.get("MYSTIC_AUTOTEST_STYLE", "equilibre"))
    app.ia.actualiser()
    if not attendre(lambda: app.ia.etat["disponible"], 40):
        return {"ia_disponible": False}
    d.regler("modele", modele)
    etapes["ia_disponible"] = app.ia.prete
    app.fenetre.setProperty("pageActive", "tirage")
    c.poserQuestion("Comment va évoluer ma vie sentimentale dans les prochains mois ?")
    c.choisirMethode("passe_present_futur")
    c.nouveau()
    c.session.completer()
    c._analyser()
    c.tirageChange.emit()
    # Annulation immédiate d'une génération
    c.interpreter()
    attendre(lambda: bool(c._texte), 400)
    debut = time.monotonic()
    c.arreter()
    etapes["ia_annulation"] = c.etat == "repos" and time.monotonic() - debut < 1
    # Lecture complète, en mesurant la fluidité de l'interface
    debut = dernier = time.monotonic()
    blocages: list[list] = []
    piles: list[str] = []
    surveille = True
    principal = threading.get_ident()

    def guetter():
        """Note ce que fait le fil graphique lorsqu'il ne répond plus depuis une demi-seconde."""
        signale = 0.0
        while surveille:
            if time.monotonic() - dernier > 0.5 and signale != dernier and len(piles) < 5:
                signale = dernier
                pile = traceback.extract_stack(sys._current_frames()[principal])
                piles.append(" > ".join(f"{Path(x.filename).name}:{x.lineno} {x.name}" for x in pile[-4:]))
            time.sleep(0.05)
    threading.Thread(target=guetter, daemon=True).start()
    c.interpreter()
    while c.etat != "repos" and time.monotonic() - debut < 1800:
        app.qt.processEvents()
        if time.monotonic() - dernier > 0.25:
            blocages.append([round(dernier - debut, 1), round(time.monotonic() - dernier, 2)])
        dernier = time.monotonic()
        time.sleep(0.005)
    surveille = False
    blocage = max((b[1] for b in blocages), default=0)
    rapport["ia"] = {"modele": modele, "duree_s": round(time.monotonic() - debut, 1), "blocages_s": blocages, "piles": piles, "moteur": c.moteur,
                     "alertes": c.alertes, "cartes": [x["nom"] for x in c.tirage["cartes"]], "texte": c._texte}
    presentes = {x["numero"] for x in c.tirage["cartes"]}
    etapes["ia_lecture"] = "locale" in c.moteur and "règles" not in c.moteur and len(c._texte) > 400
    etapes["ia_rubriques"] = c._texte.count("## ") >= 4 and "Synthèse" in c._texte
    etapes["ia_aucune_carte_inventee"] = not cartes_absentes(c._texte, d.jeu, presentes)
    etapes["ia_personnalisee"] = "Camille" in c._texte and "profil dans ce tirage" in c._texte
    etapes["ia_cite_les_cartes"] = sum(x["nom"].split(" ", 1)[-1] in c._texte.replace("’", "'") for x in c.tirage["cartes"]) >= 2
    etapes["ia_interface_fluide"] = blocage < 1.0
    if c.etat != "repos":
        return {**etapes, "ia_dans_le_temps_imparti": False}
    c.demander("Quelle carte est la plus favorable, et pourquoi ?")
    attendre(lambda: c.etat == "repos", 600)
    rapport["ia"]["discussion"] = c._echanges[-1]["texte"]
    etapes["ia_discussion"] = len(c._echanges[-1]["texte"]) > 60
    # Même question reposée, à deux : la comparaison et les deux profils doivent apparaître.
    precedente = c.identifiant
    c.reprendre(precedente)
    c.session.completer()
    c._analyser()
    c.tirageChange.emit()
    c.interpreter()
    attendre(lambda: c.etat == "repos", 1800)
    rapport["ia"]["suite"] = {"texte": c._texte, "alertes": c.alertes, "suivi": c.analyse["suivi"]}
    etapes["ia_suivi"] = "Depuis votre dernier tirage" in c._texte and "règles" not in c.moteur
    from PySide6.QtCore import QMetaObject
    pile = [app.fenetre.contentItem()]
    while pile:
        e = pile.pop()
        if e.metaObject().className().startswith("Plateau"):
            QMetaObject.invokeMethod(e, "retourner")
        pile.extend(e.childItems())
    attendre(lambda: False, 2)
    capturer("06-lecture-ia")
    return etapes

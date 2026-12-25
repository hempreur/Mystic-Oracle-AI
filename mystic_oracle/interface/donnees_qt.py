"""Réglages, bibliothèque, historique, journal, statistiques et sauvegardes exposés à QML."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from .. import __version__
from ..chemins import DONNEES, lire_json
from ..coeur.cartes import DOMAINES, Bibliotheque, ErreurJeu
from ..coeur.contexte import analyser_question
from ..coeur.personne import ACCORDS, FICHE, SITUATIONS, profil, valider, valider_fiche
from ..coeur.regles import AVERTISSEMENT, NIVEAUX, analyser
from ..coeur.session import ORIENTATIONS, CarteTiree, SessionTirage
from ..coeur.suivi import comparer, recurrences
from ..coeur.tirages import CATEGORIES, ROLES, STATUTS, CatalogueTirages, ErreurTirage, preparer
from ..ia.consignes import STYLES
from ..stockage.base import REGLAGES, Base
from ..stockage.export import date_lisible, en_pdf, en_texte
from ..stockage.sauvegarde import NOM_BASE, ErreurSauvegarde, restaurer, sauvegarder
from ..systeme import mises_a_jour, rappel
from .outils_qt import Tache, chemin_local, url

PAYS = lire_json(DONNEES / "pays.json")
NOMS_DOMAINES_SOURCES = {s["id"]: s for s in lire_json(DONNEES / "sources.json")}


class Donnees(QObject):
    reglagesChange = Signal()
    jeuxChange = Signal()
    historiqueChange = Signal()
    journalChange = Signal()
    methodesChange = Signal()
    personneChange = Signal()  # émis aussi quand on confirme la personne déjà active
    personnesChange = Signal()
    jourChange = Signal()
    miseAJourChange = Signal()
    remplacees = Signal()  # une restauration a tout changé
    message = Signal(str, str)

    def __init__(self, dossier: Path, parent=None):
        super().__init__(parent)
        self.dossier = Path(dossier)
        self._maj: dict = {"etat": "", "texte": "", "page": "", "nouvelle": False}
        self._ouvrir()

    def _ouvrir(self) -> None:
        self._passagere: dict = {}  # personne non mémorisée, oubliée à la fermeture
        self.base = Base(self.dossier / NOM_BASE)
        self.bibliotheque = Bibliotheque(self.dossier)
        self.tirages = CatalogueTirages(self.dossier)
        self._reglages = self.base.reglages()

    # --- réglages
    def valeur(self, cle: str):
        return self._reglages[cle]

    @Slot(str, "QVariant")
    def regler(self, cle: str, valeur) -> None:
        attendu = type(REGLAGES[cle])
        valeur = attendu(valeur)
        if self._reglages[cle] != valeur:
            self._reglages[cle] = valeur
            self.base.regler(cle, valeur)
            self.reglagesChange.emit()

    reglages = Property("QVariantMap", lambda self: self._reglages, notify=reglagesChange)
    niveaux = Property("QVariantList", lambda self: [{"id": k, "nom": v["nom"]} for k, v in NIVEAUX.items()], constant=True)
    orientations = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in ORIENTATIONS.items()], constant=True)
    styles = Property("QVariantList", lambda self: [{"id": k, "nom": v[0]} for k, v in STYLES.items()], constant=True)
    accords = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in ACCORDS.items()], constant=True)
    situations = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in SITUATIONS.items()], constant=True)
    domaines = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in DOMAINES.items()], constant=True)
    roles = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in ROLES.items()], constant=True)
    version = Property(str, lambda self: __version__, constant=True)
    avertissement = Property(str, lambda self: AVERTISSEMENT, constant=True)
    sources = Property("QVariantList", lambda self: list(NOMS_DOMAINES_SOURCES.values()), constant=True)
    dossierDonnees = Property(str, lambda self: str(self.dossier), constant=True)

    # --- personne qui consulte
    def personne_active(self) -> dict:
        if self._passagere:
            return profil(self._passagere)
        choisie = next((p for p in self.base.personnes() if p["id"] == self._reglages["personne"]), None)
        return profil(choisie) if choisie else {}

    personne = Property("QVariantMap", personne_active, notify=personneChange)
    personnes = Property("QVariantList", lambda self: [profil(p) for p in self.base.personnes()], notify=personnesChange)
    pays = Property("QStringList", lambda self: PAYS, constant=True)

    @Slot(str, str, str, result="QVariantMap")
    def verifierPersonne(self, nom: str, naissance: str, pays: str) -> dict:
        """Contrôle la saisie en direct. L'âge s'affiche dès que la date est lisible."""
        resultat = {"valide": False, "erreur": "", "age": -1, "resume": ""}
        try:
            p = profil(valider("x", naissance, "xx"))
            resultat.update(age=p["age"], resume=f"{p['date']} : {p['age_texte']}")
        except ErreurTirage as err:
            resultat["erreur_date"] = str(err)
        try:
            valider(nom, naissance, pays)
            resultat["valide"] = True
        except ErreurTirage as err:
            resultat["erreur"] = str(err)
        return resultat

    @Slot(int, str, str, str, bool, result=bool)
    def enregistrerPersonne(self, identifiant: int, nom: str, naissance: str, pays: str, memoriser: bool) -> bool:
        """Identité seule : la partie facultative de la fiche est conservée telle quelle."""
        return self.enregistrerFiche(identifiant, {**self.fiche(identifiant), "nom": nom, "date": naissance, "pays": pays},
                                     memoriser, True)

    @Slot(int, result="QVariantMap")
    def fiche(self, identifiant: int) -> dict:
        """Fiche complète, coordonnées et notes comprises. Sert uniquement à l'affichage."""
        p = self._passagere if identifiant == -1 else self.base.personne(identifiant)
        return {**FICHE, **(p.get("fiche") or {}), **profil(p)} if p else {}

    @Slot(int, "QVariantMap", bool, bool, result=bool)
    def enregistrerFiche(self, identifiant: int, champs: dict, memoriser: bool, activer: bool) -> bool:
        try:
            p = {**valider(champs.get("nom", ""), champs.get("date", ""), champs.get("pays", "")), "fiche": valider_fiche(champs)}
        except ErreurTirage as err:
            self.message.emit(str(err), "alerte")
            return False
        if memoriser and not activer:
            self.base.enregistrer_personne(p, identifiant)
            self.personnesChange.emit()
            if identifiant and identifiant == self._reglages["personne"]:
                self.personneChange.emit()
            return True
        if memoriser:
            self._passagere = {}
            self.regler("personne", self.base.enregistrer_personne(p, identifiant))
        else:
            if identifiant > 0:
                self.base.supprimer_personne(identifiant)
            self._passagere = {**p, "id": -1}
            self.regler("personne", 0)
        self.personnesChange.emit()
        self.personneChange.emit()
        return True

    @Slot(int)
    def choisirPersonne(self, identifiant: int) -> None:
        self._passagere = {}
        self.regler("personne", identifiant)
        self.personneChange.emit()

    def personne_par_id(self, identifiant: int) -> dict:
        p = self.base.personne(identifiant)
        return profil(p) if p else {}

    def reprendre_personne(self, identifiant: int, instantane: dict) -> None:
        """Retrouve la personne d'une ancienne consultation, même si son profil n'a pas été mémorisé."""
        if self.base.personne(identifiant or 0):
            self.choisirPersonne(identifiant)
        elif instantane:
            self._passagere = {**valider(instantane["nom"], instantane["date"], instantane["pays"]), "id": -1,
                               "fiche": valider_fiche(instantane)}
            self.regler("personne", 0)
            self.personneChange.emit()

    @Slot(int, bool)
    def supprimerFiche(self, identifiant: int, avec_consultations: bool) -> None:
        self.base.supprimer_personne(identifiant, avec_consultations)
        self.supprimerPersonne(identifiant)
        self.historiqueChange.emit()

    @Slot(int, result="QVariantMap")
    def suiviPersonne(self, identifiant: int) -> dict:
        """Consultations et cartes récurrentes d'une fiche."""
        jeu, analyses = self.jeu, self.base.analyses_de(identifiant, 500)
        retours = [{**r, "image": url(jeu.image(r["numero"])) if r["numero"] in jeu.cartes else ""}
                   for r in recurrences(analyses)[:8]] if len(analyses) > 1 else []
        return {"consultations": self._lignes(self.base.lister(personne=identifiant)), "retours": retours, "nombre": len(analyses)}

    @Slot(int, str)
    def exporterFiche(self, identifiant: int, adresse: str) -> None:
        """Toutes les données d'une personne, pour répondre à sa demande d'accès."""
        fiche = self.fiche(identifiant)
        if not fiche:
            return
        lignes = ["FICHE DE " + fiche["nom"].upper(), f"Naissance : {fiche['date']}, {fiche['pays']}"]
        noms = {"activite": "Activité", "residence": "Pays de résidence", "telephone": "Téléphone", "courriel": "Courriel", "notes": "Notes privées"}
        lignes += [f"Accord : {ACCORDS[fiche['accord']]}", f"Situation : {SITUATIONS[fiche['situation']]}"]
        lignes += [f"{nom} : {fiche[cle]}" for cle, nom in noms.items() if fiche[cle]]
        textes = [en_texte(c) for x in self.base.lister(personne=identifiant, limite=100000) if (c := self.base.lire(x["id"]))]
        jours = self.base.toutes_cartes_du_jour(identifiant)
        if jours:
            textes.append("CARTES DU JOUR\n" + "\n".join(f"{j['jour']} : lame {j['numero']}. {j['note']}" for j in jours))
        contenu = "\n".join(lignes) + "\n\n" + ("\n" + "=" * 60 + "\n\n").join(textes)
        self._ecrire(lambda f: f.write_text(contenu, encoding="utf-8-sig"), adresse, ".txt")

    @Slot(int)
    def supprimerPersonne(self, identifiant: int) -> None:
        self.base.supprimer_personne(identifiant)
        if self._reglages["personne"] == identifiant:
            self.regler("personne", 0)
            self.personneChange.emit()
        self.personnesChange.emit()

    # --- jeux et cartes
    @property
    def jeu(self):
        return self.bibliotheque.jeux.get(self._reglages["jeu"]) or self.bibliotheque.jeux["oracle61"]

    def _jeux(self) -> list[dict]:
        return [{"id": j.id, "nom": j.nom, "nombre": len(j), "integre": j.integre} for j in self.bibliotheque.jeux.values()]

    jeux = Property("QVariantList", _jeux, notify=jeuxChange)
    jeuActif = Property("QVariantMap", lambda self: {"id": self.jeu.id, "nom": self.jeu.nom, "nombre": len(self.jeu),
                        "dos": url(self.jeu.dos()), "integre": self.jeu.integre,
                        "description": self.jeu.infos.get("description", "")}, notify=jeuxChange)

    def _cartes(self) -> list[dict]:
        jeu = self.jeu
        return [{"numero": n, "nom": c["nom"], "image": url(jeu.image(n)), "categorie": c["categorie"],
                 "mots": ", ".join(c["mots_cles"]), "envers": bool(c["orientation"]["regle_documentee"])}
                for n, c in sorted(jeu.cartes.items())]

    cartes = Property("QVariantList", _cartes, notify=jeuxChange)
    categories = Property("QVariantList", lambda self: [{"id": k, "nom": v} for k, v in self.jeu.categories.items()],
                          notify=jeuxChange)

    @Slot(str)
    def choisirJeu(self, identifiant: str) -> None:
        self.regler("jeu", identifiant)
        self.jeuxChange.emit()

    @Slot(int, result="QVariantMap")
    def carte(self, numero: int) -> dict:
        jeu = self.jeu
        if numero not in jeu.cartes:
            return {}
        c = jeu.carte(numero)
        associations = []
        for p in jeu.associations_de(numero):
            autre = next(n for n in p["cartes"] if n != numero)
            if autre in jeu.cartes:
                associations.append({"numero": autre, "nom": jeu.carte(autre)["nom"], "image": url(jeu.image(autre)),
                                     "tonalite": p["tonalite"], "texte": p["texte"],
                                     "documentee": p.get("statut") == "documentee"})
        modificateur = jeu.modificateurs.get(numero)
        return {
            "numero": numero, "nom": c["nom"], "image": url(jeu.image(numero)),
            "categorie": jeu.categories.get(c["categorie"], c["categorie"]), "polarite": c["polarite"],
            "mots": ", ".join(c["mots_cles"]), "symbolique": c["symbolique"], "conseil": c["conseil"],
            "positif": c["significations"]["positif"], "defavorable": c["significations"]["defavorable"],
            "neutre": c["significations"]["neutre"], "interpretations": c["interpretations"],
            "temporel": c["temporel"] or "", "envers": c["orientation"]["envers"] or "",
            "note_documentaire": c["note_documentaire"], "personnalisee": bool(c.get("personnalisee")),
            "voisinage": modificateur["texte"] if modificateur else "", "associations": associations,
            "sources": "\n".join(f"{NOMS_DOMAINES_SOURCES[s]['titre']} ({NOMS_DOMAINES_SOURCES[s]['editeur']})"
                                 for s in c["sources"] if s in NOMS_DOMAINES_SOURCES),
            "note": self.base.note_carte(jeu.id, numero)}

    @Slot(int, str)
    def noterCarte(self, numero: int, texte: str) -> None:
        self.base.noter_carte(self.jeu.id, numero, texte)

    @Slot(int, str, str)
    def modifierCarte(self, numero: int, champ: str, texte: str) -> None:
        valeur: object = texte.strip()
        if champ == "mots_cles":
            valeur = [m.strip() for m in texte.split(",") if m.strip()]
        try:
            self.bibliotheque.modifier(self.jeu.id, numero, champ, valeur)
        except (ErreurJeu, OSError) as err:
            self.message.emit(str(err), "alerte")
        self.jeuxChange.emit()

    @Slot(int)
    def retablirCarte(self, numero: int) -> None:
        self.bibliotheque.retablir(self.jeu.id, numero)
        self.jeuxChange.emit()

    @Slot(str)
    def importerJeu(self, adresse: str) -> None:
        try:
            identifiant = self.bibliotheque.importer(chemin_local(adresse))
        except (ErreurJeu, OSError) as err:
            self.message.emit(f"Importation impossible. {err}", "alerte")
            return
        self.choisirJeu(identifiant)
        self.message.emit(f"« {self.jeu.nom} » est importé et sélectionné.", "succes")

    @Slot(str)
    def exporterJeu(self, adresse: str) -> None:
        self._ecrire(lambda f: self.bibliotheque.exporter(self.jeu.id, f), adresse, ".zip")

    @Slot(str)
    def supprimerJeu(self, identifiant: str) -> None:
        try:
            self.bibliotheque.supprimer(identifiant)
        except (ErreurJeu, OSError) as err:
            self.message.emit(str(err), "alerte")
        if self._reglages["jeu"] == identifiant:
            self.regler("jeu", "oracle61")
        self.jeuxChange.emit()

    def _ecrire(self, action, adresse: str, suffixe: str) -> bool:
        cible = chemin_local(adresse)
        if cible.suffix.lower() != suffixe:
            cible = cible.with_name(cible.name + suffixe)
        try:
            action(cible)
        except (OSError, sqlite3.Error) as err:
            self.message.emit(f"Écriture impossible : {getattr(err, 'strerror', None) or err}", "alerte")
            return False
        self.message.emit(f"Fichier enregistré : {cible.name}", "succes")
        return True

    # --- méthodes de tirage
    def _methodes(self) -> list[dict]:
        ordre = list(CATEGORIES)
        liste = [{"id": t["id"], "nom": t["nom"], "categorie": t["categorie"], "groupe": CATEGORIES[t["categorie"]],
                  "nombre": len(t["positions"]) or 0, "variable": t["variable"] or "", "statut": STATUTS[t["statut"]],
                  "documentee": t["statut"] != "personnalisee", "description": t["description"]}
                 for t in self.tirages.tous()]
        return sorted(liste, key=lambda m: ordre.index(m["categorie"]))

    methodes = Property("QVariantList", _methodes, notify=methodesChange)

    @Slot(str, result="QVariantMap")
    def methode(self, identifiant: str) -> dict:
        return dict(self.tirages.obtenir(identifiant))

    @Slot("QVariantMap", result=str)
    def enregistrerMethode(self, methode: dict) -> str:
        try:
            nouvelle = self.tirages.enregistrer(methode)
        except (ErreurTirage, KeyError, TypeError, ValueError, OSError) as err:
            self.message.emit(str(err), "alerte")
            return ""
        self.methodesChange.emit()
        self.message.emit(f"Méthode « {nouvelle['nom']} » enregistrée.", "succes")
        return nouvelle["id"]

    @Slot(str)
    def supprimerMethode(self, identifiant: str) -> None:
        try:
            self.tirages.supprimer(identifiant)
        except (ErreurTirage, OSError) as err:
            self.message.emit(str(err), "alerte")
        self.methodesChange.emit()

    # --- historique
    @Slot(str, bool, result="QVariantList")
    def consultations(self, recherche: str, favoris: bool) -> list[dict]:
        return self._lignes(self.base.lister(recherche, favoris))

    @staticmethod
    def _lignes(consultations: list[dict]) -> list[dict]:
        return [{**c, "date": date_lisible(c["cree_le"]), "favori": bool(c["favori"]), "suite_de": c["suite_de"] or 0,
                 "personne_id": c["personne_id"] or 0,
                 "domaine": DOMAINES.get(c["domaine"], c["domaine"]), "cartes": ", ".join(c["cartes"])}
                for c in consultations]

    @Slot(int, result="QVariantMap")
    def consultation(self, identifiant: int) -> dict:
        from .lecture import riche
        c = self.base.lire(identifiant)
        if not c:
            return {}
        jeu = self.bibliotheque.jeux.get(c["jeu"])
        cartes = [{"numero": x["numero"], "nom": x["nom"], "titre": x["titre"], "envers": x["envers"],
                   "image": url(jeu.image(x["numero"])) if jeu and x["numero"] in jeu.cartes else ""}
                  for x in c["analyse"]["cartes"]]
        from ..stockage.export import markdown_en_html
        p = c["analyse"].get("personne") or {}
        b = c["analyse"].get("partenaire") or {}
        noms = " et ".join(f"{x['nom']}, {x['age_texte']}" for x in (p, b) if x)
        precedente = self.base.lire(c["suite_de"]) if c["suite_de"] else None
        suivi = {}
        if precedente:
            suivi = {**comparer(precedente["analyse"], c["analyse"], precedente["cree_le"], c["cree_le"]),
                     "id": precedente["id"], "date": date_lisible(precedente["cree_le"])}
        return {"suivi": suivi, "id": c["id"], "date": date_lisible(c["cree_le"]), "personne": noms, "question": c["question"], "methode": c["methode_nom"],
                "domaine": DOMAINES.get(c["domaine"], ""), "favori": bool(c["favori"]), "notes": c["notes"],
                "moteur": c["moteur"], "cartes": cartes, "html": markdown_en_html(c["interpretation"]),
                "echanges": [{"role": e["role"], "texte": riche(e["texte"])} for e in c["echanges"]]}

    @Slot(int, str)
    def noterConsultation(self, identifiant: int, notes: str) -> None:
        self.base.modifier(identifiant, notes=notes)

    @Slot(int, bool)
    def mettreEnFavori(self, identifiant: int, favori: bool) -> None:
        self.base.modifier(identifiant, favori=int(favori))
        self.historiqueChange.emit()

    @Slot(int)
    def supprimerConsultation(self, identifiant: int) -> None:
        self.base.supprimer(identifiant)
        self.historiqueChange.emit()

    @Slot()
    def toutSupprimer(self) -> None:
        self.base.tout_supprimer()
        self.historiqueChange.emit()
        self.message.emit("Toutes les consultations sont supprimées définitivement.", "succes")

    @Slot(int, str, str)
    def exporter(self, identifiant: int, format_: str, adresse: str) -> None:
        c = self.base.lire(identifiant)
        if not c:
            return
        if format_ == "txt":
            self._ecrire(lambda f: f.write_text(en_texte(c), encoding="utf-8-sig"), adresse, ".txt")
            return
        jeu = self.bibliotheque.jeux.get(c["jeu"])
        images = {x["numero"]: jeu.image(x["numero"]) for x in c["analyse"]["cartes"] if jeu and x["numero"] in jeu.cartes}

        def pdf(cible: Path):
            en_pdf(c, cible, images)
            if not cible.exists() or not cible.stat().st_size:
                raise OSError("le PDF n'a pas pu être créé")
        self._ecrire(pdf, adresse, ".pdf")

    # --- carte du jour
    def _qui(self) -> int:
        return max(0, self.personne_active().get("id", 0))

    def _carte_qml(self, x: dict) -> dict:
        jeu = self.bibliotheque.jeux.get(x["jeu"])
        if jeu is None or x["numero"] not in jeu.cartes:
            return {"jour": x["jour"], "numero": x["numero"], "nom": "Carte d'un jeu supprimé", "image": "", "envers": False, "note": x["note"]}
        c = jeu.carte(x["numero"])
        methode = preparer(self.tirages.obtenir("carte_du_jour"))
        lue = analyser(jeu, methode, [CarteTiree(x["numero"], bool(x["envers"]), 1, "principale", 1)], analyser_question(""),
                       self.personne_active())["cartes"][0]
        return {"jour": x["jour"], "numero": x["numero"], "nom": c["nom"], "image": url(jeu.image(x["numero"])), "envers": bool(x["envers"]),
                "texte": lue["texte"], "conseil": c["conseil"], "mots": ", ".join(c["mots_cles"]), "symbolique": c["symbolique"],
                "note": x["note"]}

    @Slot(str, result="QVariantMap")
    def carteDuJour(self, jour: str) -> dict:
        x = self.base.carte_du_jour(jour or date.today().isoformat(), self._qui())
        return self._carte_qml(x) if x else {}

    @Slot(result="QVariantMap")
    def tirerCarteDuJour(self) -> dict:
        """Une seule carte par jour et par personne, tirée au sort comme dans un tirage ordinaire."""
        jour = date.today().isoformat()
        if not self.base.carte_du_jour(jour, self._qui()):
            s = SessionTirage(self.jeu, preparer(self.tirages.obtenir("carte_du_jour")), self.valeur("orientation"), None)
            carte = s.choisir(s.hasard.randrange(s.restantes))
            self.base.noter_carte_du_jour(jour, self._qui(), self.jeu.id, carte.numero, carte.envers)
            self.jourChange.emit()
        return self.carteDuJour(jour)

    @Slot(str, str)
    def noterJour(self, jour: str, note: str) -> None:
        self.base.annoter_carte_du_jour(jour, self._qui(), note)

    @Slot(int, result="QVariantMap")
    def calendrier(self, decalage: int) -> dict:
        """Mois affiché, sous forme de semaines complètes commençant le lundi."""
        aujourdhui = date.today()
        rang = aujourdhui.year * 12 + aujourdhui.month - 1 + decalage
        premier = date(rang // 12, rang % 12 + 1, 1)
        noms = ("Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre")
        tirees = {x["jour"]: x for x in self.base.cartes_du_mois(premier.isoformat()[:7], self._qui())}
        jours = []
        for i in range(42):
            j = premier + timedelta(days=i - premier.weekday())
            x, jeu = tirees.get(j.isoformat()), None
            if x:
                jeu = self.bibliotheque.jeux.get(x["jeu"])
            connue = bool(jeu and x["numero"] in jeu.cartes)
            jours.append({"jour": j.isoformat(), "n": j.day, "dedans": j.month == premier.month, "aujourdhui": j == aujourdhui,
                          "tiree": bool(x), "nom": jeu.carte(x["numero"])["nom"] if connue else "",
                          "image": url(jeu.image(x["numero"])) if connue else "", "envers": bool(x and x["envers"])})
        while not any(j["dedans"] for j in jours[-7:]):
            del jours[-7:]
        return {"titre": f"{noms[premier.month - 1]} {premier.year}", "jours": jours, "nombre": len(tirees)}

    rappelDisponible = Property(bool, lambda self: rappel.disponible(), constant=True)

    @Slot(bool, str, result=bool)
    def programmerRappel(self, actif: bool, heure: str) -> bool:
        try:
            if actif:
                rappel.activer(heure)
            else:
                rappel.desactiver()
        except rappel.ErreurRappel as err:
            self.message.emit(str(err), "alerte")
            self.reglagesChange.emit()  # remet l'interrupteur dans sa vraie position
            return False
        self.regler("heure_rappel", heure if actif else self.valeur("heure_rappel"))
        self.regler("rappel", actif)
        self.message.emit(f"Rappel programmé chaque jour à {heure}." if actif else "Le rappel est retiré.", "succes")
        return True

    # --- mises à jour
    miseAJour = Property("QVariantMap", lambda self: self._maj, notify=miseAJourChange)

    @Slot()
    def chercherMiseAJour(self) -> None:
        if self._maj["etat"] == "recherche":
            return
        self._etat_maj(etat="recherche", texte="Recherche en cours", nouvelle=False)
        Tache(self, lambda _: mises_a_jour.verifier(__version__), reussie=lambda r: self._etat_maj(etat="fait", **r),
              echouee=lambda e: self._etat_maj(etat="erreur", nouvelle=False, texte=str(e) if isinstance(e, mises_a_jour.ErreurMiseAJour)
                                               else "La recherche a échoué.")).lancer()

    def _etat_maj(self, **valeurs) -> None:
        self._maj = {**self._maj, **valeurs}
        self.miseAJourChange.emit()

    @Slot()
    def ouvrirPageVersion(self) -> None:
        QDesktopServices.openUrl(QUrl(mises_a_jour.PAGE + "/latest"))

    # --- journal
    @Slot(str, result="QVariantList")
    def pagesJournal(self, recherche: str) -> list[dict]:
        return [{**j, "date": date_lisible(j["cree_le"]), "question": j["question"] or "", "consultation": j["consultation"] or 0}
                for j in self.base.lire_journal(recherche)]

    @Slot(int, str, str, str, int, result=int)
    def ecrireJournal(self, identifiant: int, titre: str, texte: str, humeur: str, consultation: int) -> int:
        resultat = self.base.ecrire_journal(titre.strip() or "Sans titre", texte, humeur, identifiant or None, consultation or None)
        self.journalChange.emit()
        return resultat

    @Slot(int)
    def supprimerPage(self, identifiant: int) -> None:
        self.base.supprimer_journal(identifiant)
        self.journalChange.emit()

    @Slot(result="QVariantMap")
    def statistiques(self) -> dict:
        s = self.base.statistiques()
        for d in s["domaines"]:
            d["nom"] = DOMAINES.get(d["nom"], d["nom"])
        mois = ("janv.", "févr.", "mars", "avril", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")
        for m in s["mois"]:
            annee, numero = m["nom"].split("-")
            m["nom"] = f"{mois[int(numero) - 1]} {annee}"
        for c in s["cartes"]:
            c["image"] = url(self.jeu.image(c["numero"])) if c["numero"] in self.jeu.cartes else ""
        return s

    # --- sauvegarde
    @Slot(str)
    def sauvegarder(self, adresse: str) -> None:
        self._ecrire(lambda f: sauvegarder(self.dossier, f), adresse, ".zip")

    @Slot(str)
    def restaurer(self, adresse: str) -> None:
        self.base.fermer()
        try:
            restaurer(chemin_local(adresse), self.dossier)
        except (ErreurSauvegarde, OSError) as err:
            self._ouvrir()
            self.message.emit(f"Restauration impossible. {err}", "alerte")
            return
        self._ouvrir()
        for signal in (self.reglagesChange, self.jeuxChange, self.methodesChange, self.historiqueChange, self.journalChange,
                       self.personnesChange, self.personneChange,
                       self.jourChange, self.remplacees):
            signal.emit()
        self.message.emit("Vos données sont restaurées.", "succes")

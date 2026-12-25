"""Réglages, bibliothèque, historique, journal, statistiques et sauvegardes exposés à QML."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from .. import __version__
from ..chemins import DONNEES, lire_json
from ..coeur.cartes import DOMAINES, Bibliotheque, ErreurJeu
from ..coeur.personne import profil, valider
from ..coeur.regles import AVERTISSEMENT, NIVEAUX
from ..coeur.session import ORIENTATIONS
from ..coeur.tirages import CATEGORIES, ROLES, STATUTS, CatalogueTirages, ErreurTirage
from ..stockage.base import REGLAGES, Base
from ..stockage.export import date_lisible, en_pdf, en_texte
from ..stockage.sauvegarde import NOM_BASE, ErreurSauvegarde, restaurer, sauvegarder
from .outils_qt import chemin_local, url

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
    remplacees = Signal()  # une restauration a tout changé
    message = Signal(str, str)

    def __init__(self, dossier: Path, parent=None):
        super().__init__(parent)
        self.dossier = Path(dossier)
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
        try:
            p = valider(nom, naissance, pays)
        except ErreurTirage as err:
            self.message.emit(str(err), "alerte")
            return False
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
        return [{**c, "date": date_lisible(c["cree_le"]), "favori": bool(c["favori"]),
                 "domaine": DOMAINES.get(c["domaine"], c["domaine"]), "cartes": ", ".join(c["cartes"])}
                for c in self.base.lister(recherche, favoris)]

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
        return {"id": c["id"], "date": date_lisible(c["cree_le"]), "personne": f"{p['nom']}, {p['age_texte']}" if p else "", "question": c["question"], "methode": c["methode_nom"],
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
                       self.remplacees):
            signal.emit()
        self.message.emit("Vos données sont restaurées.", "succes")

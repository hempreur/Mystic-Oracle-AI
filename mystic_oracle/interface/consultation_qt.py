"""Déroulement d'une consultation : question, tirage, interprétation et discussion."""

from __future__ import annotations

import copy
import re
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from ..coeur.contexte import analyser_question, carte_theme, recommander
from ..coeur.regles import TITRES, analyser, rediger, repondre
from ..coeur.session import CarteTiree, SessionTirage
from ..coeur.suivi import comparer, recurrences
from ..coeur.tirages import STATUTS, ErreurTirage, nommer, preparer
from ..ia.consignes import LONGUEURS, STYLES, messages_discussion, messages_interpretation
from ..ia.ollama import Annulee, ErreurIA
from ..ia.verification import adresser, corriger, verifier_retours
from ..stockage.base import maintenant
from ..stockage.export import date_lisible
from .lecture import ModeleLecture, decouper, riche, uniformiser
from .outils_qt import url

SANS_IA = "Lecture par les règles locales, sans IA générative"
SOUTIEN = (
    "Ce que vous écrivez me préoccupe, et un tirage de cartes n'est pas la bonne réponse. Vous n'avez pas à traverser cela "
    "en restant seul(e).\n\nEn France, vous pouvez appeler le **3114**, le numéro national de prévention du suicide, "
    "gratuitement, à toute heure. En cas de danger immédiat, appelez le **15** ou le **112**. Ailleurs, composez le numéro "
    "d'urgence de votre pays.\n\nSi vous le pouvez, prévenez maintenant une personne en qui vous avez confiance, et "
    "demandez-lui de rester avec vous.")


def _synthese(texte: str) -> str:
    """Synthèse de la lecture précédente, seul passage transmis à l'IA."""
    m = re.search(rf"(?ms)^## {re.escape(TITRES['synthese'])}\s*\n(.+?)(?=^## |\Z)", texte)
    return re.sub(r"[*\s]+", " ", m[1]).strip()[:500] if m else ""


class Consultation(QObject):
    contexteChange = Signal()
    methodeChange = Signal()
    tirageChange = Signal()
    lectureChange = Signal()
    discussionChange = Signal()
    remise = Signal()  # nouveau paquet : l'interface vide le plateau
    message = Signal(str, str)
    personneRequise = Signal()  # il faut savoir pour qui l'on tire les cartes

    def __init__(self, donnees, ia, parent=None):
        super().__init__(parent)
        self.donnees, self.ia = donnees, ia
        self.lignes = ModeleLecture(self)
        self._question, self._contexte = "", analyser_question("")
        self._personne: dict = {}
        self._partenaire: dict = {}
        self._suite_de = 0  # consultation précédente sur la même question
        self._pretes_a_comparer: set[int] = set()  # cartes du tirage précédent, citables dans la rubrique de suivi
        self._methode_id, self._parametre, self._mode = "croix", "", "main"
        self.session: SessionTirage | None = None
        self.analyse: dict | None = None
        self._texte, self._moteur, self._alertes = "", "", []
        self._echanges: list[dict] = []
        self._etat = "repos"  # repos, interpretation, discussion
        self._perimee = False
        self._jeton = None
        self._identifiant = 0
        self._erreur_parametre = ""
        self._tampon = QTimer(self, interval=90, singleShot=True, timeout=self._rafraichir)
        self._revelation = QTimer(self, interval=30, timeout=self._reveler)
        self._a_reveler, self._numero = "", 0
        donnees.jeuxChange.connect(self._jeu_modifie)
        donnees.remplacees.connect(self.nouveau)
        donnees.personneChange.connect(self._personne_modifiee)
        donnees.methodesChange.connect(self._methodes_modifiees)
        self.nouveau()

    # --- question et méthode
    @Slot(str)
    def poserQuestion(self, texte: str) -> None:
        texte = texte.strip()[:1000]
        if texte == self._question:
            return
        ancien = self._theme()
        self._suite_de = 0  # une autre question n'est plus la suite de la précédente
        self._question, self._contexte = texte, analyser_question(texte)
        self.contexteChange.emit()
        # La carte thème dépend du domaine : on prépare un nouveau paquet tant que rien n'est tiré.
        if self.session and not self.session.principales and self._theme() != ancien:
            self._preparer()
        elif self.session and self.session.complet:
            self._analyser()

    @Slot(str)
    def choisirMethode(self, identifiant: str) -> None:
        if identifiant != self._methode_id:
            self._methode_id = identifiant
            self._parametre = self._parametre_propose()
            self._preparer()
        self.methodeChange.emit()

    def _parametre_propose(self) -> str:
        """Le profil évite de saisir deux fois la date de naissance ou le nom."""
        p = self.donnees.personne_active()
        return {"libre": "5", "chemin_de_vie": p.get("date", ""), "chiffre_cosmique": p.get("nom", ""),
                "prenom": p.get("nom", "").split(" ")[0]}.get(self.donnees.tirages.obtenir(self._methode_id)["variable"], "")

    def _personne_modifiee(self) -> None:
        self.arreter()
        ancienne, nouvelle = self._personne, self.donnees.personne_active()
        self._parametre = self._parametre_propose()
        entamee = bool(self.session and self.session.principales)
        if entamee and (not ancienne or ancienne["id"] == nouvelle.get("id")) and nouvelle:
            # Même personne corrigée, ou ancienne consultation sans profil : les cartes restent, la lecture est à refaire.
            change = {k: v for k, v in ancienne.items() if k != "id"} != {k: v for k, v in nouvelle.items() if k != "id"}
            self._personne = nouvelle
            if self.session.complet:
                self._analyser()
            self._perimee = self._perimee or change and bool(self._texte)
            self.tirageChange.emit()
            self.lectureChange.emit()
        else:
            self.nouveau()
        self.contexteChange.emit()

    def _sans_personne(self) -> bool:
        if self._personne:
            return False
        self.personneRequise.emit()
        return True

    @Slot(str)
    def definirParametre(self, texte: str) -> None:
        self._parametre = texte.strip()
        self._preparer()

    @Slot(str)
    def definirMode(self, mode: str) -> None:
        if mode in ("main", "physique") and mode != self._mode:
            self._mode = mode
            self._preparer()

    def _theme(self) -> int | None:
        if not self.donnees.tirages.obtenir(self._methode_id)["carte_theme"]:
            return None
        return carte_theme(self.donnees.jeu, self._contexte) or None

    @Slot(int)
    def choisirPartenaire(self, identifiant: int) -> None:
        """Seconde personne d'un tirage à deux (0 : aucune)."""
        if identifiant and identifiant == self._personne.get("id"):
            return
        self._partenaire = self.donnees.personne_par_id(identifiant)
        self._preparer()

    @Slot(int, result=bool)
    def reprendre(self, identifiant: int) -> bool:
        """Repose la même question, pour la même personne, et garde le lien avec le tirage précédent."""
        c = self.donnees.base.lire(identifiant)
        if not c:
            return False
        a = c["analyse"]
        self.donnees.reprendre_personne(c["personne_id"] or 0, a.get("personne") or {})
        self._question, self._contexte = c["question"], analyser_question(c["question"])
        connue = c["methode_id"] in {t["id"] for t in self.donnees.tirages.tous()}
        self._methode_id = c["methode_id"] if connue else "croix"
        self._parametre = self._parametre_propose()
        self._partenaire = self.donnees.personne_par_id((a.get("partenaire") or {}).get("id", 0))
        self._suite_de = identifiant
        self._preparer()
        return True

    @Slot()
    def nouveau(self) -> None:
        self._suite_de = 0
        self._preparer()

    def _a_deux(self) -> str:
        return self.donnees.tirages.obtenir(self._methode_id).get("deux", "")

    def _preparer(self) -> None:
        """Prépare un paquet mélangé. Le mélange ne dépend ni de la question ni de l'IA."""
        self.arreter()
        self._personne = self.donnees.personne_active()
        if self._partenaire:  # fiche modifiée, supprimée ou devenue la personne principale
            p = self.donnees.personne_par_id(self._partenaire["id"])
            self._partenaire = {} if p.get("id") == self._personne.get("id") else p
        self.session, self.analyse = None, None
        self._texte, self._moteur, self._alertes, self._echanges = "", "", [], []
        self._identifiant, self._perimee, self._erreur_parametre = 0, False, ""
        if self._methode_id not in {t["id"] for t in self.donnees.tirages.tous()}:
            self._methode_id = "croix"
        methode = self.donnees.tirages.obtenir(self._methode_id)
        try:
            if methode["variable"] and not self._parametre:
                raise ErreurTirage("")
            self._verifier_duo(methode)
            self.session = SessionTirage(self.donnees.jeu, self._nommee(preparer(methode, self._parametre)),
                                         self.donnees.valeur("orientation"), self._theme())
        except ErreurTirage as err:
            self._erreur_parametre = str(err)
        self.lignes.remplacer([])
        for signal in (self.contexteChange, self.remise, self.methodeChange, self.tirageChange, self.lectureChange, self.discussionChange):
            signal.emit()

    def _verifier_duo(self, methode: dict) -> None:
        if methode.get("deux") == "requis" and not self._partenaire:
            raise ErreurTirage("Choisissez la seconde personne pour ce tirage.")
        if methode["id"] == "couple" and self._partenaire and (self._partenaire["mineur"] or self._personne.get("mineur")):
            raise ErreurTirage("Avec une personne mineure, choisissez « Lien entre deux personnes ».")

    def _nommee(self, methode: dict) -> dict:
        return nommer(methode, self._personne.get("nom", ""), self._partenaire.get("nom", ""))

    def _jeu_modifie(self) -> None:
        if self.session and self.session.jeu is not self.donnees.jeu:
            self.nouveau()

    def _methodes_modifiees(self) -> None:
        if self._methode_id not in {t["id"] for t in self.donnees.tirages.tous()}:
            self.nouveau()

    # --- tirage
    def _essayer(self, action):
        if self.session is None:
            return None
        try:
            resultat = action()
        except ErreurTirage as err:
            self.message.emit(str(err), "info")
            return None
        if self.session.complet:
            self._analyser()
        self.tirageChange.emit()
        return resultat

    @Slot(result=bool)
    def melanger(self) -> bool:
        if self.session is None:
            return False
        if self.session.principales:
            self.nouveau()
            return True
        self.session.melanger()
        self.tirageChange.emit()
        return True

    @Slot(result=int)
    def couper(self) -> int:
        return self._essayer(lambda: self.session.couper()) or 0

    @Slot(int, result=bool)
    def choisir(self, rang: int) -> bool:
        return not self._sans_personne() and self._essayer(lambda: self.session.choisir(rang)) is not None

    @Slot(result=bool)
    def choisirAuHasard(self) -> bool:
        s = self.session
        return not self._sans_personne() and self._essayer(lambda: s.choisir(s.hasard.randrange(s.restantes))) is not None

    @Slot(int, bool, result=bool)
    def saisir(self, numero: int, envers: bool) -> bool:
        return not self._sans_personne() and self._essayer(lambda: self.session.saisir(numero, envers)) is not None

    @Slot()
    def annulerSaisie(self) -> None:
        if self.session and self._mode == "physique" and not self._texte:
            self.session.annuler_derniere()
            self.analyse = None
            self.tirageChange.emit()

    @Slot(int, str, int, bool, result=bool)
    def ajouterCarte(self, position: int, nature: str, numero: int, envers: bool) -> bool:
        """Carte complémentaire ou de recouvrement, réellement tirée (numero = 0) ou saisie."""
        if self._etat != "repos":
            return False
        carte = self._essayer(lambda: self.session.ajouter_carte(position, nature, numero or None, envers))
        if carte is None:
            return False
        nom = self.donnees.jeu.carte(carte.numero)["nom"]
        titre = next(c["titre"] for c in self.analyse["cartes"] if c["numero"] == carte.numero)
        if self._texte:
            self._perimee = True
            self._echanges.append({"role": "carte", "texte": f"Nouvelle carte tirée : {nom}. {titre}."})
            self.discussionChange.emit()
            self.lectureChange.emit()
        self._enregistrer()
        return True

    @Slot(result=bool)
    def recouvrirTout(self) -> bool:
        """Pose une couche complète, comme le demande la méthode du prénom."""
        if self._etat != "repos" or not self._essayer(lambda: self.session.recouvrir_tout()):
            return False
        self._perimee = bool(self._texte)
        self._enregistrer()
        self.lectureChange.emit()
        return True

    def _analyser(self) -> None:
        duo = self._partenaire if self.session.methode.get("deux") else {}
        a = analyser(self.session.jeu, self.session.methode, self.session.tirees, self._contexte, self._personne, duo)
        self._pretes_a_comparer = set()
        base, qui = self.donnees.base, self._personne.get("id", 0)
        precedente = base.lire(self._suite_de) if self._suite_de else None
        if precedente:
            actuelle = base.lire(self._identifiant) if self._identifiant else None
            a["suivi"] = {**comparer(precedente["analyse"], a, precedente["cree_le"], actuelle["cree_le"] if actuelle else maintenant()),
                          "synthese": _synthese(precedente["interpretation"])}
            self._pretes_a_comparer = {c["numero"] for c in precedente["analyse"]["cartes"]}
        passees = base.analyses_de(qui, 12, self._identifiant) if qui > 0 else []
        if len(passees) >= 3:
            sorties = {c["numero"] for c in a["cartes"] if c["nature"] != "theme"}
            a["retours"] = [r for r in recurrences([a, *passees], 3) if r["numero"] in sorties]
        self.analyse = a

    def _controler(self, texte: str, discussion: bool = False) -> tuple[str, list[str]]:
        """Retire toute carte absente. Celles du tirage précédent ne sont permises que là où l'on compare."""
        jeu, presentes = self.session.jeu, {c.numero for c in self.session.tirees}
        larges = presentes | self._pretes_a_comparer
        if discussion or not self._pretes_a_comparer:
            return corriger(texte, jeu, larges if discussion else presentes)
        morceaux, alertes = [], []
        for bloc in re.split(r"(?m)^(?=## )", texte):
            compare = bloc.startswith(f"## {TITRES['suivi']}")
            propre, a = corriger(bloc, jeu, larges if compare else presentes)
            if compare and self._moteur != SANS_IA:
                communes = self.analyse["suivi"]["communes"]
                propre, b = verifier_retours(propre, jeu, {c["numero"] for c in (*communes, *self.analyse.get("retours", []))})
                a += b
                propre += "\n\n*Cartes présentes dans les deux tirages : " + (", ".join(c["nom"] for c in communes) or "aucune") + ".*"
            morceaux.append(propre)
            alertes += [x for x in a if x not in alertes]
        return "\n\n".join(m for m in morceaux if m), alertes

    # --- interprétation
    @Slot()
    def interpreter(self) -> None:
        if not self.session or not self.session.complet or self._etat != "repos" or self._sans_personne():
            return
        self._analyser()
        self._numero += 1
        self._texte, self._alertes, self._perimee = "", [], False
        self.lignes.remplacer([])
        if self._contexte.detresse:
            self._moteur = ""
            self.lignes.remplacer([{"cle": "soutien", "titre": "Avant les cartes", "texte": riche(SOUTIEN), "numero": 0, "demi": False}])
            self.lectureChange.emit()
            return
        self._etat = "interpretation"
        niveau = self.donnees.valeur("niveau")
        if self.ia.prete:
            numero = self._numero
            self._moteur = f"Interprétation générée localement par {self.donnees.valeur('modele')}"
            self._jeton = self.ia.generer(
                messages_interpretation(self.analyse, niveau, self.donnees.valeur("style")), LONGUEURS[niveau][0],
                lambda f: self._fragment(numero, f), lambda t: self._terminee(numero, t), lambda e: self._echec(numero, e),
                self._ecart_de_style())
        else:
            self._lecture_locale()
        self.lectureChange.emit()

    def _ecart_de_style(self) -> float:
        return STYLES.get(self.donnees.valeur("style"), STYLES["equilibre"])[2]

    def _lecture_locale(self) -> None:
        self._moteur = SANS_IA
        texte = rediger(self.analyse, self.donnees.valeur("niveau"))
        if self.donnees.valeur("animations"):
            self._a_reveler = texte
            self._texte = ""
            self._revelation.start()
        else:
            self._terminee(self._numero, texte)

    def _reveler(self) -> None:
        avance = max(14, len(self._a_reveler) // 90)
        self._texte = self._a_reveler[:len(self._texte) + avance]
        if len(self._texte) >= len(self._a_reveler):
            self._revelation.stop()
            self._terminee(self._numero, self._a_reveler)
        else:
            self._rafraichir()

    def _fragment(self, numero: int, texte: str) -> None:
        if numero != self._numero or self._etat != "interpretation":
            return
        premier = not self._texte
        self._texte += texte
        if premier:
            self.lectureChange.emit()
        if not self._tampon.isActive():
            self._tampon.start()

    def _rafraichir(self) -> None:
        if self.analyse and self._etat == "interpretation":
            debut = time.monotonic()
            self.lignes.remplacer(decouper(self._texte, self.analyse["cartes"]))
            # Ordinateur très sollicité par l'IA : l'affichage s'espace au lieu de ralentir l'interface.
            self._tampon.setInterval(int(min(900, max(90, 5000 * (time.monotonic() - debut)))))

    def _terminee(self, numero: int, texte: str) -> None:
        if numero != self._numero or self._etat != "interpretation":
            return
        self._tampon.stop()
        self._texte, self._alertes = self._controler(uniformiser(texte))
        self._texte = adresser(self._texte, self._personne.get("nom", ""))
        self._etat, self._jeton = "repos", None
        self.lignes.remplacer(decouper(self._texte, self.analyse["cartes"]))
        self._enregistrer()
        self.lectureChange.emit()

    def _echec(self, numero: int, err: Exception) -> None:
        if numero != self._numero or self._etat != "interpretation":
            return
        self._tampon.stop()
        self._jeton = None
        if isinstance(err, Annulee):
            self._etat = "repos"
            self._interrompue()
            return
        self.message.emit(f"{err if isinstance(err, ErreurIA) else 'Erreur inattendue du modèle.'} "
                          "La lecture utilise les règles locales.", "alerte")
        self.ia.actualiser()
        self._lecture_locale()
        self.lectureChange.emit()

    def _interrompue(self) -> None:
        """Conserve ce qui a déjà été écrit, une fois contrôlé, et le signale."""
        if self._texte.strip():
            self._texte, self._alertes = self._controler(self._texte)
            self._alertes.insert(0, "Lecture interrompue : le texte est incomplet.")
            self.lignes.remplacer(decouper(self._texte, self.analyse["cartes"]))
        self.lectureChange.emit()

    @Slot()
    def arreter(self) -> None:
        """Annule immédiatement la génération en cours."""
        if self._etat == "repos":
            return
        etat, self._etat = self._etat, "repos"
        self._numero += 1
        self._tampon.stop()
        self._revelation.stop()
        if self._jeton:
            self._jeton.annuler()
            self._jeton = None
        if etat == "interpretation":
            self._interrompue()
        else:
            if self._echanges and self._echanges[-1]["role"] == "assistant" and not self._echanges[-1]["texte"].strip():
                self._echanges[-1]["texte"] = "(réponse interrompue)"
            self.discussionChange.emit()
            self.lectureChange.emit()

    # --- discussion
    @Slot(str)
    def demander(self, demande: str) -> None:
        demande = demande.strip()[:1000]
        if not demande or not self.analyse or not self._texte or self._etat != "repos":
            return
        self._echanges.append({"role": "user", "texte": demande})
        if analyser_question(demande).detresse:
            self._echanges.append({"role": "assistant", "texte": SOUTIEN})
            self.discussionChange.emit()
            return
        niveau = self.donnees.valeur("niveau")
        if not self.ia.prete:
            self._echanges.append({"role": "assistant", "texte": repondre(self.analyse, demande, niveau)})
            self.discussionChange.emit()
            self._enregistrer()
            return
        precedents = [e for e in self._echanges[:-1] if e["role"] != "carte"]
        messages = messages_discussion(self.analyse, self._texte, precedents, demande, niveau, self.donnees.valeur("style"))
        self._echanges.append({"role": "assistant", "texte": ""})
        self._etat = "discussion"
        self._numero += 1
        numero = self._numero

        def actuel() -> bool:
            return numero == self._numero and self._etat == "discussion"

        def fragment(texte):
            if actuel():
                self._echanges[-1]["texte"] += texte
                self.discussionChange.emit()

        def fin(texte):
            if actuel():
                propre, alertes = self._controler(texte, discussion=True)
                self._echanges[-1]["texte"] = propre + "".join(f"\n\n*{a}*" for a in alertes)
                self._etat, self._jeton = "repos", None
                self._enregistrer()
                self.discussionChange.emit()
                self.lectureChange.emit()

        def echec(err):
            if actuel():
                self._etat, self._jeton = "repos", None
                self._echanges[-1]["texte"] = repondre(self.analyse, demande, niveau)
                self.message.emit(f"{err} Réponse fournie par les règles locales.", "alerte")
                self._enregistrer()
                self.discussionChange.emit()
                self.lectureChange.emit()
        self._jeton = self.ia.generer(messages, 700, fragment, fin, echec, self._ecart_de_style())
        self.discussionChange.emit()
        self.lectureChange.emit()

    # --- enregistrement
    def _enregistrer(self) -> None:
        if not self._texte or not self.donnees.valeur("historique"):
            return
        commun = {"interpretation": self._texte, "niveau": self.donnees.valeur("niveau"), "moteur": self._moteur,
                  "tirees": [c.en_dict() for c in self.session.tirees], "analyse": self.analyse, "echanges": self._echanges}
        if self._identifiant and self.donnees.base.lire(self._identifiant):
            self.donnees.base.modifier(self._identifiant, **commun)
        else:
            self._identifiant = self.donnees.base.ajouter({
                **commun, "question": self._question, "domaine": self.analyse["domaine"],
                "methode_id": self.session.methode["id"], "methode_nom": self.session.methode["nom"],
                "personne_id": self._personne["id"] if self._personne.get("id", 0) > 0 else None, "suite_de": self._suite_de or None,
                "jeu": self.session.jeu.id, "mode": self._mode, "methode": self.session.methode})
        self.donnees.historiqueChange.emit()

    @Slot(int, result=bool)
    def rouvrir(self, identifiant: int) -> bool:
        """Restaure une ancienne consultation, avec la possibilité de la poursuivre."""
        c = self.donnees.base.lire(identifiant)
        if not c:
            return False
        jeu = self.donnees.bibliotheque.jeux.get(c["jeu"])
        numeros = [x["numero"] for x in c["tirees"]]
        if jeu is None or any(n not in jeu.cartes for n in numeros):
            self.message.emit("Le jeu de cartes de cette consultation n'est plus installé.", "alerte")
            return False
        self.arreter()
        if self.donnees.valeur("jeu") != jeu.id:
            self.donnees.choisirJeu(jeu.id)
        self._question, self._contexte = c["question"], analyser_question(c["question"])
        connue = c["methode_id"] in {t["id"] for t in self.donnees.tirages.tous()}
        self._methode_id = c["methode_id"] if connue else "croix"
        self._mode = c["mode"]
        self._personne = c["analyse"].get("personne") or {}
        self._partenaire = c["analyse"].get("partenaire") or {}
        self._suite_de = c["suite_de"] or 0
        precedente = self.donnees.base.lire(self._suite_de) if self._suite_de else None
        self._pretes_a_comparer = {x["numero"] for x in precedente["analyse"]["cartes"]} if precedente else set()
        self.session = SessionTirage(jeu, c["methode"], self.donnees.valeur("orientation"))
        self.session.tirees = [CarteTiree(**x) for x in c["tirees"]]
        self.session.carte_theme = next((x.numero for x in self.session.tirees if x.nature == "theme"), None)
        self.session.paquet = [n for n in self.session.paquet if n not in numeros]
        self.analyse, self._texte, self._moteur = c["analyse"], c["interpretation"], c["moteur"]
        self._echanges, self._alertes, self._identifiant, self._perimee = c["echanges"], [], identifiant, False
        self._erreur_parametre = ""
        self.lignes.remplacer(decouper(self._texte, self.analyse["cartes"]))
        for signal in (self.contexteChange, self.remise, self.methodeChange, self.tirageChange, self.lectureChange, self.discussionChange):
            signal.emit()
        return True

    # --- propriétés
    def _suite_qml(self) -> dict:
        c = self.donnees.base.lire(self._suite_de) if self._suite_de else None
        return {"id": c["id"], "date": date_lisible(c["cree_le"]), "cartes": ", ".join(x["nom"] for x in c["analyse"]["cartes"])} if c else {}

    def _contexte_qml(self) -> dict:
        noms = {t["id"]: t["nom"] for t in self.donnees.tirages.tous()}
        from ..coeur.cartes import DOMAINES
        return {"domaine": DOMAINES[self._contexte.domaine] if self._question else "", "horizon": self._contexte.horizon or "",
                "precautions": self._contexte.precautions, "detresse": self._contexte.detresse,
                "recommandations": [{**r, "nom": noms[r["id"]]} for r in recommander(self._contexte)]}

    def _methode_qml(self) -> dict:
        m = self.session.methode if self.session else self._nommee(copy.deepcopy(self.donnees.tirages.obtenir(self._methode_id)))
        invites = {"chemin_de_vie": "Date de naissance (JJ/MM/AAAA)", "chiffre_cosmique": "Prénom et nom",
                   "prenom": "Prénom", "libre": "Nombre de cartes (1 à 30)"}
        return {"id": m["id"], "nom": m["nom"], "nombre": len(m["positions"]), "positions": m["positions"],
                "description": m["description"], "regle": m["regle"], "statut": STATUTS[m["statut"]],
                "documentee": m["statut"] != "personnalisee", "variable": m["variable"] or "",
                "invite": invites.get(m["variable"], ""), "parametre": self._parametre, "calcul": m.get("calcul", ""),
                "erreur": self._erreur_parametre, "recouvrement": m.get("recouvrement", True), "couches": m.get("recouvrements", 0), "deux": m.get("deux", ""),
                "sources": [s for s in self.donnees.sources if s["id"] in m["sources"]]}

    def _tirage_qml(self) -> dict:
        s = self.session
        if s is None:
            return {"pret": False, "complet": False, "attendues": 0, "choisies": 0, "restantes": 0, "cartes": [], "coupe": 0, "couches": 0}
        details = {c["numero"]: c for c in self.analyse["cartes"]} if self.analyse else {}
        places = {p["n"]: p for p in s.methode["positions"]}
        cartes = []
        for c in s.tirees:
            place = places.get(c.position, {"titre": "Carte thème", "x": 0, "y": 0})
            d = details.get(c.numero, {})
            cartes.append({"numero": c.numero, "nom": s.jeu.carte(c.numero)["nom"], "image": url(s.jeu.image(c.numero)),
                           "envers": c.envers, "position": c.position, "nature": c.nature, "ordre": c.ordre,
                           "titre": d.get("titre") or place["titre"], "x": place["x"], "y": place["y"],
                           "texte": d.get("texte", ""), "mots": ", ".join(d.get("mots_cles", [])),
                           "symbolique": d.get("symbolique", ""), "tonalite": d.get("polarite", 0)})
        return {"pret": True, "complet": s.complet, "attendues": s.attendues, "choisies": len(s.principales),
                "restantes": s.restantes, "cartes": cartes, "coupe": s.coupe or 0,
                "couches": min((s.couches(p) for p in range(1, s.attendues + 1)), default=0)}

    def _details(self) -> dict:
        if not self.analyse:
            return {}
        a = self.analyse
        return {"associations": a["associations"], "tensions": a["tensions"], "tons": a["tons"], "temporalite": a["temporalite"],
                "suivi": a.get("suivi") or {}, "retours": a.get("retours", []), "resonances": a.get("resonances", []), "reflexion": a.get("reflexion", ""),
                "dominants": a["dominants"], "tendance": a["tendance"], "oui_non": a["oui_non"] or {}, "domaine": a["domaine_nom"]}

    personne = Property("QVariantMap", lambda self: self._personne, notify=contexteChange)
    partenaire = Property("QVariantMap", lambda self: self._partenaire, notify=contexteChange)
    suite = Property("QVariantMap", lambda self: self._suite_qml(), notify=contexteChange)
    question = Property(str, lambda self: self._question, notify=contexteChange)
    contexte = Property("QVariantMap", _contexte_qml, notify=contexteChange)
    methode = Property("QVariantMap", _methode_qml, notify=methodeChange)
    tirage = Property("QVariantMap", _tirage_qml, notify=tirageChange)
    details = Property("QVariantMap", _details, notify=tirageChange)
    mode = Property(str, lambda self: self._mode, notify=methodeChange)
    lecture = Property(QObject, lambda self: self.lignes, constant=True)
    aUneLecture = Property(bool, lambda self: bool(self._texte), notify=lectureChange)
    etat = Property(str, lambda self: self._etat, notify=lectureChange)
    moteur = Property(str, lambda self: self._moteur, notify=lectureChange)
    alertes = Property("QVariantList", lambda self: self._alertes, notify=lectureChange)
    perimee = Property(bool, lambda self: self._perimee, notify=lectureChange)
    identifiant = Property(int, lambda self: self._identifiant, notify=lectureChange)
    echanges = Property("QVariantList", lambda self: [{"role": e["role"], "texte": riche(e["texte"])} for e in self._echanges],
                        notify=discussionChange)

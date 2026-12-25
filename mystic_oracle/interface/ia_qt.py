"""État de l'IA locale, téléchargement de modèles et génération, sans bloquer l'interface."""

from __future__ import annotations

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from ..ia import materiel
from ..ia.ollama import Annulation, Annulee, ClientOllama, ErreurIA, demarrer_ollama, trouver_ollama
from .outils_qt import Tache

PAGE_OLLAMA = "https://ollama.com/download"


class GestionIA(QObject):
    etatChange = Signal()
    materielChange = Signal()
    telechargementChange = Signal()
    message = Signal(str, str)  # texte, genre

    def __init__(self, donnees, parent=None):
        super().__init__(parent)
        self.donnees = donnees
        self.catalogue = materiel.catalogue()
        self._etat = {"disponible": False, "installe": bool(trouver_ollama()), "version": "", "modeles": [],
                      "verification": True}
        self._materiel: dict = {"ram_go": 0, "coeurs": 0, "gpus": [], "vram_go": 0, "marque": "", "systeme": ""}
        self._telechargement: dict = {}
        self._jeton_pull: Annulation | None = None
        self._essai_demarrage = False
        Tache(self, lambda _: materiel.detecter(), reussie=self._materiel_lu).lancer()
        self.minuteur = QTimer(self, interval=20000, timeout=self.actualiser)
        self.minuteur.start()

    def client(self) -> ClientOllama:
        return ClientOllama(port=int(self.donnees.valeur("port_ollama")))

    # --- état
    @Slot()
    def actualiser(self) -> None:
        client = self.client()

        def verifier(_):
            try:
                return client.version(), client.modeles()
            except ErreurIA:
                return None
        Tache(self, verifier, reussie=self._etat_lu, echouee=lambda _: self._etat_lu(None)).lancer()

    def _etat_lu(self, resultat) -> None:
        ancien = dict(self._etat)
        if resultat:
            version, modeles = resultat
            self._etat = {"disponible": True, "installe": True, "version": version, "modeles": modeles, "verification": False}
            noms = [m["nom"] for m in modeles]
            choisi = self.donnees.valeur("modele")
            if noms and choisi not in noms:
                connus = [m["nom"] for m in self.catalogue if m["nom"] in noms]
                self.donnees.regler("modele", connus[-1] if connus else noms[0])
        else:
            self._etat = {"disponible": False, "installe": bool(trouver_ollama()), "version": "", "modeles": [],
                          "verification": False}
            if self._etat["installe"] and not self._essai_demarrage and self.donnees.valeur("utiliser_ia"):
                self._essai_demarrage = True
                self.demarrer()
        if ancien != self._etat:
            self.etatChange.emit()

    @Slot()
    def demarrer(self) -> None:
        client = self.client()
        self._etat["verification"] = True
        self.etatChange.emit()

        def fini(reussi):
            if not reussi:
                self.message.emit("Ollama n'a pas pu démarrer. Ouvrez-le depuis le menu Démarrer.", "alerte")
            self.actualiser()
        Tache(self, lambda _: demarrer_ollama(client), reussie=fini, echouee=lambda _: fini(False)).lancer()

    def _materiel_lu(self, infos) -> None:
        self._materiel = infos
        self.materielChange.emit()

    @Slot()
    def ouvrirPageOllama(self) -> None:
        QDesktopServices.openUrl(QUrl(PAGE_OLLAMA))

    @property
    def prete(self) -> bool:
        return bool(self._etat["disponible"] and self.donnees.valeur("utiliser_ia")
                    and self.donnees.valeur("modele") in [m["nom"] for m in self._etat["modeles"]])

    # --- modèles
    @Slot(str)
    def telecharger(self, nom: str) -> None:
        if self._jeton_pull or not self._etat["disponible"]:
            return
        jeton = self._jeton_pull = Annulation()
        client = self.client()
        self._telechargement = {"nom": nom, "etat": "Préparation", "part": 0.0, "fait_go": 0, "total_go": 0}
        self.telechargementChange.emit()

        def travail(signaler):
            for e in client.telecharger(nom, jeton):
                signaler(e)

        def fini(texte, genre):
            self._jeton_pull = None
            self._telechargement = {}
            self.telechargementChange.emit()
            self.message.emit(texte, genre)
            self.actualiser()

        def echec(err):
            if isinstance(err, Annulee):
                fini("Téléchargement interrompu. Il reprendra où il s'est arrêté.", "info")
            else:
                fini(str(err) if isinstance(err, ErreurIA) else "Le téléchargement a échoué.", "alerte")

        def reussi(_):
            self.donnees.regler("modele", nom)
            fini(f"{nom} est prêt.", "succes")
        Tache(self, travail, progres=self._progres, reussie=reussi, echouee=echec).lancer()

    def _progres(self, e: dict) -> None:
        if not self._jeton_pull:
            return
        # Les fichiers annexes sont minuscules : on suit la couche la plus lourde.
        if e["total"] > 50e6:
            self._telechargement.update(part=e["fait"] / e["total"], fait_go=round(e["fait"] / 1e9, 2),
                                        total_go=round(e["total"] / 1e9, 2), etat="Téléchargement")
        elif "verif" in e["etat"]:
            self._telechargement.update(etat="Vérification")
        self.telechargementChange.emit()

    @Slot()
    def annulerTelechargement(self) -> None:
        if self._jeton_pull:
            self._jeton_pull.annuler()

    @Slot(str)
    def supprimerModele(self, nom: str) -> None:
        client = self.client()
        Tache(self, lambda _: client.supprimer(nom), reussie=lambda _: self.actualiser(),
              echouee=lambda e: self.message.emit(str(e), "alerte")).lancer()

    @Slot()
    def libererMemoire(self) -> None:
        nom, client = self.donnees.valeur("modele"), self.client()
        if nom:
            Tache(self, lambda _: client.liberer(nom), reussie=lambda _: self.message.emit("Mémoire libérée.", "succes"),
                  echouee=lambda e: self.message.emit(str(e), "alerte")).lancer()

    # --- génération
    def generer(self, messages: list[dict], longueur: int, fragment, reussie, echouee, ecart: float = 0.0) -> Annulation:
        jeton, client, v = Annulation(), self.client(), self.donnees.valeur
        options = {"materiel": v("materiel"), "contexte": int(v("contexte")), "temperature": min(1.0, max(0.1, float(v("temperature")) + ecart)),
                   "conserver": v("conserver_modele"), "longueur": longueur}
        modele = v("modele")

        def travail(signaler):
            morceaux = []
            for texte in client.discuter(modele, messages, jeton, **options):
                morceaux.append(texte)
                signaler(texte)
            return "".join(morceaux)
        Tache(self, travail, progres=fragment, reussie=reussie, echouee=echouee).lancer()
        return jeton

    def fermer(self) -> None:
        self.minuteur.stop()
        self.annulerTelechargement()

    def _catalogue(self) -> list[dict]:
        installes = {m["nom"] for m in self._etat["modeles"]}
        conseille = materiel.recommander_modele(self._materiel) if self._materiel["ram_go"] else ""
        return [{**m, "installe": m["nom"] in installes, "conseille": m["nom"] == conseille} for m in self.catalogue]

    etat = Property("QVariantMap", lambda self: self._etat, notify=etatChange)
    estPrete = Property(bool, lambda self: self.prete, notify=etatChange)
    infosMateriel = Property("QVariantMap", lambda self: self._materiel, notify=materielChange)
    modelesProposes = Property("QVariantList", _catalogue, notify=etatChange)
    telechargement = Property("QVariantMap", lambda self: self._telechargement, notify=telechargementChange)

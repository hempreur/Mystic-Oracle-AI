"""Assemblage et démarrage de l'application."""

from __future__ import annotations

import hashlib
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import (
    Q_ARG,
    QLibraryInfo,
    QLocale,
    QMetaObject,
    QObject,
    QPoint,
    QtMsgType,
    QTranslator,
    QUrl,
    Slot,
    qInstallMessageHandler,
)
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle

from . import NOM_APPLICATION, __version__
from .chemins import RESSOURCES, dossier_utilisateur
from .interface.ambiance import Ambiance
from .interface.consultation_qt import Consultation
from .interface.donnees_qt import Donnees
from .interface.ia_qt import GestionIA

PAGES = ("accueil", "tirage", "jour", "clients", "bibliotheque", "historique", "journal", "statistiques", "parametres")
QML = Path(__file__).parent / "interface" / "qml"
journal = logging.getLogger("mystic_oracle")


def _journaliser(dossier: Path) -> None:
    """Journal technique local : aucune question ni interprétation n'y est écrite."""
    gestion = RotatingFileHandler(dossier / "journal-technique.log", maxBytes=300_000, backupCount=1, encoding="utf-8")
    gestion.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.basicConfig(level=logging.WARNING, handlers=[gestion], force=True)

    def depuis_qt(genre, contexte, texte):
        if genre != QtMsgType.QtDebugMsg:
            journal.warning("Qt : %s (%s:%s)", texte, Path(contexte.file or "?").name, contexte.line)
            AVERTISSEMENTS_QT.append(texte)
    qInstallMessageHandler(depuis_qt)
    sys.excepthook = lambda t, v, tb: journal.error("Erreur non gérée", exc_info=(t, v, tb))


AVERTISSEMENTS_QT: list[str] = []


class Ecran(QObject):
    """Une fenêtre sans bordure doit calculer elle-même la zone libre, pour ne pas couvrir la barre des tâches."""

    @Slot(int, int, result="QVariantMap")
    def zoneLibre(self, x: int, y: int) -> dict:
        ecran = QGuiApplication.screenAt(QPoint(x, y)) or QGuiApplication.primaryScreen()
        z = ecran.availableGeometry()
        return {"x": z.x(), "y": z.y(), "largeur": z.width(), "hauteur": z.height()}


class Guichet(QObject):
    """Reçoit les demandes des autres lancements par un canal local, réservé au compte de l'utilisateur."""

    def __init__(self, montrer):
        super().__init__()
        self._montrer, self._prises = montrer, []
        self.serveur = QLocalServer(self)
        self.serveur.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        QLocalServer.removeServer(_canal())
        self.serveur.newConnection.connect(self._accueillir)
        if not self.serveur.listen(_canal()):
            journal.warning("Canal local indisponible : %s", self.serveur.errorString())

    @Slot()
    def _accueillir(self) -> None:
        while prise := self.serveur.nextPendingConnection():
            self._prises.append(prise)
            prise.readyRead.connect(self._lire)
        self._lire()

    @Slot()
    def _lire(self) -> None:
        """Sous Windows, le message arrive après la connexion : on l'attend sans bloquer l'interface."""
        for prise in list(self._prises):
            if demande := bytes(prise.readAll()).decode("utf-8", "ignore").strip():
                self._prises.remove(prise)
                self._montrer(demande)
                prise.disconnectFromServer()
                prise.deleteLater()
            elif prise.state() == QLocalSocket.LocalSocketState.UnconnectedState:
                self._prises.remove(prise)
                prise.deleteLater()


class Application:
    def __init__(self, arguments: list[str], dossier: Path | None = None):
        QQuickStyle.setStyle("Basic")
        QQuickWindow.setDefaultAlphaBuffer(True)  # indispensable à la transparence de la fenêtre
        self.qt = QGuiApplication.instance() or QGuiApplication(arguments)
        self.qt.setApplicationName(NOM_APPLICATION)
        self.qt.setApplicationVersion(__version__)
        self.qt.setWindowIcon(QIcon(str(RESSOURCES / "images/icone.png")))
        self.dossier = Path(dossier or dossier_utilisateur())
        _journaliser(self.dossier)
        QLocale.setDefault(QLocale(QLocale.Language.French, QLocale.Country.France))
        self.traducteur = QTranslator()
        if self.traducteur.load("qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            self.qt.installTranslator(self.traducteur)
        for police in sorted((RESSOURCES / "polices").glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(police))
        self.qt.setFont(QFont("Mulish", 10))
        self.donnees = Donnees(self.dossier)
        self.ia = GestionIA(self.donnees)
        self.consultation = Consultation(self.donnees, self.ia)
        self.ecran = Ecran()
        self.ambiance = Ambiance(self.donnees)
        self.moteur = QQmlApplicationEngine()
        racine = self.moteur.rootContext()
        for nom, objet in (("donnees", self.donnees), ("ia", self.ia), ("consultation", self.consultation),
                           ("ecran", self.ecran), ("ambiance", self.ambiance)):
            racine.setContextProperty(nom, objet)
        racine.setContextProperty("ressources", QUrl.fromLocalFile(str(RESSOURCES)).toString())
        self.moteur.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
        if not self.moteur.rootObjects():
            raise RuntimeError("L'interface n'a pas pu être chargée. Voir journal-technique.log.")
        self.fenetre = self.moteur.rootObjects()[0]
        self.qt.aboutToQuit.connect(self.fermer)
        self.ia.actualiser()

    def ecouter(self) -> None:
        """Un second lancement, ou le rappel quotidien, ramène cette fenêtre au premier plan."""
        self.guichet = Guichet(self.montrer)

    def montrer(self, page: str) -> None:
        QMetaObject.invokeMethod(self.fenetre, "activer", Q_ARG("QVariant", page if page in PAGES else ""))

    def fermer(self) -> None:
        self.consultation.arreter()
        self.ia.fermer()

    def executer(self) -> int:
        code = self.qt.exec()
        del self.moteur  # détruit l'interface avant les objets qu'elle utilise
        self.donnees.base.fermer()
        return code


def _instance_unique():
    """Évite deux fenêtres écrivant dans la même base. Renvoie None si une instance est ouverte."""
    from PySide6.QtCore import QLockFile
    verrou = QLockFile(str(dossier_utilisateur() / "application.verrou"))
    verrou.setStaleLockTime(0)
    return verrou if verrou.tryLock(200) else None


def _canal() -> str:
    empreinte = hashlib.sha256(str(dossier_utilisateur()).encode()).hexdigest()[:16]
    return f"mystic-oracle-ai-{empreinte}"


def _appeler_instance(page: str) -> bool:
    """Transmet la demande à la fenêtre déjà ouverte."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # sans quoi Windows ferait seulement clignoter la barre des tâches
    prise = QLocalSocket()
    prise.connectToServer(_canal())
    if not prise.waitForConnected(1500):
        return False
    prise.write((page or "-").encode())
    prise.flush()
    prise.waitForBytesWritten(1500)
    # La fenêtre ouverte raccroche dès qu'elle a lu la demande.
    return prise.state() == QLocalSocket.LocalSocketState.UnconnectedState or prise.waitForDisconnected(4000)


def prioriser_interface() -> None:
    """Sans carte graphique, l'IA occupe tous les cœurs : l'interface passe légèrement devant elle pour rester fluide."""
    if sys.platform == "win32":
        import ctypes
        noyau = ctypes.windll.kernel32
        noyau.GetCurrentProcess.restype = ctypes.c_void_p
        noyau.SetPriorityClass(ctypes.c_void_p(noyau.GetCurrentProcess()), 0x8000)  # ABOVE_NORMAL_PRIORITY_CLASS


def _alerter(texte: str) -> None:
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, texte, NOM_APPLICATION, 0x40)
    else:
        print(texte, file=sys.stderr)


def lancer(arguments: list[str]) -> int:
    if "--autotest" in arguments:
        from .autotest import executer
        i = arguments.index("--autotest")
        return executer(Path(arguments[i + 1]) if len(arguments) > i + 1 else None)
    if "--rappel" in arguments:
        from .rappel_quotidien import executer as rappeler
        return rappeler(arguments)
    page = arguments[arguments.index("--page") + 1] if "--page" in arguments[:-1] else ""
    verrou = _instance_unique()
    if verrou is None:
        if not _appeler_instance(page):
            _alerter("Mystic Oracle AI est déjà ouvert.")
        return 0
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MysticOracleAI.Application")
        prioriser_interface()
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    try:
        application = Application(arguments)
    except Exception as err:  # noqa: BLE001 - une fenêtre qui ne s'ouvre pas doit s'expliquer
        journal.exception("Démarrage impossible")
        _alerter(f"Mystic Oracle AI n'a pas pu démarrer.\n\n{err}\n\nDétails : {dossier_utilisateur() / 'journal-technique.log'}")
        return 1
    application.ecouter()
    if page:
        application.montrer(page)
    return application.executer()

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import "composants"
import "pages"

ApplicationWindow {
    id: racine
    title: "Mystic Oracle AI"
    width: 1480; height: 880
    minimumWidth: 1120; minimumHeight: 680
    visible: true
    color: "transparent"
    palette { toolTipBase: "#1A0F45"; toolTipText: "#F6F1FF"; dark: "#A98BEA" }
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinimizeButtonHint | Qt.WindowSystemMenuHint
    property string pageActive: "accueil"
    property bool agrandie: false
    property rect avant
    readonly property bool bordee: !agrandie && visibility !== Window.FullScreen
    readonly property real voile: donnees.reglages.transparence
    readonly property var titres: ({ accueil: "Accueil", tirage: "Nouveau tirage", jour: "Carte du jour", clients: "Clients et proches", bibliotheque: "Bibliothèque des cartes", historique: "Historique", journal: "Journal personnel", statistiques: "Statistiques", parametres: "Paramètres" })

    Binding { target: Theme; property: "echelle"; value: donnees.reglages.taille_texte }
    Binding { target: Theme; property: "animations"; value: donnees.reglages.animations }
    Component.onCompleted: {
        var z = ecran.zoneLibre(x + width / 2, y + height / 2)
        width = Math.min(width, z.largeur); height = Math.min(height, z.hauteur)
        x = z.x + (z.largeur - width) / 2; y = z.y + (z.hauteur - height) / 2
    }
    function aller(page, rubrique) { pageActive = page; if (rubrique) parametres.rubrique = rubrique }
    // Aucun tirage ne commence sans savoir pour qui : le formulaire s'ouvre, puis l'action reprend.
    function avecPersonne(action) { if (donnees.personne.nom) action(); else formulaire.ouvrir(action) }
    function nouveauTirage(question, methode) { avecPersonne(() => { tirage.commencer(question, methode); pageActive = "tirage" }) }
    function rouvrir(id) { if (consultation.rouvrir(id)) { tirage.onglet = "lecture"; tirage.listeOuverte = false; pageActive = "tirage" } }
    function reprendre(id) { if (consultation.reprendre(id)) { tirage.onglet = "lecture"; tirage.listeOuverte = false; pageActive = "tirage" } }
    function voirConsultation(id) { historique.choisir(id); pageActive = "historique" }
    // Demande venue du rappel quotidien ou d'un second lancement.
    function activer(page) {
        if (visibility === Window.Minimized) showNormal()
        if (page) pageActive = page
        raise(); requestActivate()
    }
    onVisibilityChanged: (etat) => ambiance.veille(etat === Window.Minimized)
    function ouvrirCarte(n) { bibliotheque.ouvrir(n); pageActive = "bibliotheque" }
    function ecrireSur(id, question) { pageActive = "journal"; journal.nouvelle(id, question) }
    function exporter(id) { choixExport.identifiant = id; choixExport.open() }
    function basculerTaille() {
        if (visibility === Window.FullScreen) { showNormal(); return }
        if (agrandie) { agrandie = false; x = avant.x; y = avant.y; width = avant.width; height = avant.height; return }
        avant = Qt.rect(x, y, width, height)
        var z = ecran.zoneLibre(x + width / 2, y + height / 2)
        agrandie = true; x = z.x; y = z.y; width = z.largeur; height = z.hauteur
    }
    Shortcut { sequence: "F11"; onActivated: racine.visibility === Window.FullScreen ? racine.showNormal() : racine.showFullScreen() }
    Shortcut { sequence: "Ctrl+N"; onActivated: racine.nouveauTirage() }

    // Fond translucide : le bureau reste perceptible derrière la fenêtre.
    Rectangle {
        anchors.fill: parent
        radius: racine.bordee ? 16 : 0
        border { width: racine.bordee ? 1 : 0; color: "#99B58CFF" }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha("#0B0629", racine.voile) }
            GradientStop { position: 0.45; color: Qt.alpha("#1C0E4A", racine.voile) }
            GradientStop { position: 1; color: Qt.alpha("#0D0730", racine.voile) }
        }
    }

    Decor { anchors.fill: parent; saison: ambiance.decor; anime: Theme.animations && racine.active }

    // ------------------------------------------------------------------ menu latéral
    Item {
        id: menu
        width: 236
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 12 }
        MouseArea { width: parent.width; height: liens.y; onPressed: if (racine.bordee) racine.startSystemMove() }
        Column {
            id: logo
            width: parent.width; spacing: -4
            Image { source: ressources + "/images/embleme.png"; width: 104; height: 104; mipmap: true; anchors.horizontalCenter: parent.horizontalCenter }
            Titre { text: "Mystic Oracle AI"; font.pixelSize: 26; anchors.horizontalCenter: parent.horizontalCenter }
            Texte { text: "Oracle des 61 lames"; topPadding: 7; font.pixelSize: 13; color: Theme.or; anchors.horizontalCenter: parent.horizontalCenter }
        }
        Column {
            id: liens
            anchors { top: logo.bottom; topMargin: 16; left: parent.left; right: parent.right }
            spacing: 4
            Repeater {
                model: [["accueil", "house"], ["tirage", "cartes"], ["jour", "star"], ["clients", "users"], ["bibliotheque", "book-open"], ["historique", "history"], ["journal", "notebook-pen"], ["statistiques", "chart-column"], ["parametres", "settings"]]
                ItemDelegate {
                    id: lien
                    required property var modelData
                    readonly property bool actif: racine.pageActive === modelData[0]
                    width: parent.width; height: Math.max(33, Math.min(45, (menu.height - 340) / 9 - 4))
                    onClicked: racine.pageActive = modelData[0]
                    Accessible.name: racine.titres[modelData[0]]
                    contentItem: Row {
                        leftPadding: 10; spacing: 14
                        Icone { nom: lien.modelData[1]; claire: lien.actif; taille: 23; anchors.verticalCenter: parent.verticalCenter }
                        Texte { text: racine.titres[lien.modelData[0]]; font.pixelSize: 15; font.weight: lien.actif ? Font.Bold : Font.Normal; anchors.verticalCenter: parent.verticalCenter }
                    }
                    background: Rectangle {
                        radius: 11; color: lien.hovered && !lien.actif ? "#447A3FE0" : "transparent"
                        border { width: lien.actif || lien.activeFocus ? 1 : 0; color: lien.activeFocus ? Theme.champagne : "#D9B8FF" }
                        gradient: lien.actif ? gActif : null
                        Gradient { id: gActif; GradientStop { position: 0; color: "#9A55F2" } GradientStop { position: 1; color: "#4A1A9E" } }
                    }
                }
            }
        }
        Image {
            anchors { left: parent.left; right: parent.right; top: liens.bottom; bottom: jeu.top; leftMargin: -11; topMargin: 4; bottomMargin: 8 }
            source: ressources + "/images/boule.png"; mipmap: true
            fillMode: Image.PreserveAspectFit; verticalAlignment: Image.AlignBottom
            visible: height > 90
        }
        Panneau {
            id: jeu
            width: parent.width; height: 60
            anchors { bottom: statut.top; bottomMargin: 8 }
            Image { x: 13; source: donnees.jeuActif.dos; width: 26; height: 42; sourceSize.width: 78; mipmap: true; anchors.verticalCenter: parent.verticalCenter }
            Column {
                x: 52; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                Titre { width: 142; elide: Text.ElideRight; wrapMode: Text.NoWrap; text: donnees.jeuActif.nom; font.pixelSize: 14 }
                Texte { text: donnees.jeuActif.nombre + " cartes"; font.pixelSize: 12; color: Theme.texteDoux }
            }
            BoutonIcone { icone: "info"; aide: "Sources et informations"; anchors { right: parent.right; rightMargin: 7; verticalCenter: parent.verticalCenter } onClicked: racine.aller("parametres", "apropos") }
        }
        Panneau {
            id: statut
            width: parent.width; height: 60
            anchors.bottom: parent.bottom
            Rectangle { x: 17; width: 13; height: 13; radius: 7; anchors.verticalCenter: parent.verticalCenter; color: ia.estPrete ? Theme.favorable : ia.etat.verification ? Theme.champagne : "#8A7FB0" }
            Column {
                x: 46; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                Texte { font.pixelSize: 14; font.weight: Font.DemiBold; text: ia.estPrete ? "IA locale active" : ia.etat.verification ? "Recherche de l'IA" : "Règles locales" }
                Texte { width: 146; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: 12; color: Theme.texteDoux; text: ia.telechargement.nom ? "Téléchargement " + Math.round(ia.telechargement.part * 100) + " %" : ia.estPrete ? donnees.reglages.modele : "Sans IA générative" }
            }
            BoutonIcone { icone: "settings"; aide: "Configurer l'IA locale"; anchors { right: parent.right; rightMargin: 7; verticalCenter: parent.verticalCenter } onClicked: racine.aller("parametres", "ia") }
        }
    }

    // ------------------------------------------------------------------ barre de titre
    Item {
        id: barreTitre
        anchors { left: menu.right; leftMargin: 14; right: parent.right; top: parent.top }
        height: 50
        MouseArea { anchors.fill: parent; onPressed: if (racine.bordee) racine.startSystemMove(); onDoubleClicked: racine.basculerTaille() }
        Titre { anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 2; text: racine.titres[racine.pageActive]; font.pixelSize: 25 }
        Row {
            anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
            spacing: 5
            BoutonIcone { icone: "minus"; claire: true; aide: "Réduire"; onClicked: racine.showMinimized() }
            BoutonIcone { icone: racine.bordee ? "square" : "copy"; claire: true; aide: racine.bordee ? "Agrandir" : "Restaurer"; onClicked: racine.basculerTaille() }
            BoutonIcone { icone: "x"; claire: true; aide: "Fermer"; survol: "#CCB3304A"; onClicked: racine.close() }
        }
    }

    // ------------------------------------------------------------------ pages
    Item {
        anchors { left: menu.right; leftMargin: 14; right: parent.right; rightMargin: 12; top: barreTitre.bottom; bottom: parent.bottom; bottomMargin: 12 }
        PageAccueil { anchors.fill: parent; visible: racine.pageActive === "accueil" }
        PageTirage { id: tirage; anchors.fill: parent; visible: racine.pageActive === "tirage" }
        PageBibliotheque { id: bibliotheque; anchors.fill: parent; visible: racine.pageActive === "bibliotheque" }
        PageJour { anchors.fill: parent; visible: racine.pageActive === "jour" }
        PageClients { anchors.fill: parent; visible: racine.pageActive === "clients" }
        PageHistorique { id: historique; anchors.fill: parent; visible: racine.pageActive === "historique" }
        PageJournal { id: journal; anchors.fill: parent; visible: racine.pageActive === "journal" }
        PageStatistiques { anchors.fill: parent; visible: racine.pageActive === "statistiques" }
        PageParametres { id: parametres; anchors.fill: parent; visible: racine.pageActive === "parametres" }
    }

    FormulairePersonne { id: formulaire }
    Connections { target: consultation; function onPersonneRequise() { formulaire.ouvrir() } }

    // ------------------------------------------------------------------ export
    Dialogue {
        id: choixExport
        property int identifiant: 0
        property string format: "pdf"
        titre: "Exporter la consultation"; action: "Choisir l'emplacement"
        texte: "Le fichier contiendra votre question, les cartes, la lecture et vos notes."
        onValide: fichierExport.open()
        Onglets { width: parent.width; valeur: choixExport.format; model: [{ id: "pdf", nom: "PDF illustré" }, { id: "txt", nom: "Texte simple" }]; onChoisi: (f) => choixExport.format = f }
    }
    FileDialog { id: fichierExport; title: "Exporter la consultation"; fileMode: FileDialog.SaveFile; defaultSuffix: choixExport.format; nameFilters: choixExport.format === "pdf" ? ["Document PDF (*.pdf)"] : ["Texte (*.txt)"]; onAccepted: donnees.exporter(choixExport.identifiant, choixExport.format, selectedFile) }

    // ------------------------------------------------------------------ messages
    Connections { target: donnees; function onMessage(t, g) { avis.montrer(t, g) } }
    Connections { target: ia; function onMessage(t, g) { avis.montrer(t, g) } }
    Connections { target: consultation; function onMessage(t, g) { avis.montrer(t, g) } }
    Rectangle {
        id: avis
        property string genre: "info"
        function montrer(t, g) { ta.text = t; genre = g; opacity = 1; fin.interval = 3500 + t.length * 45; fin.restart() }
        parent: Overlay.overlay; z: 1000
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 74 }
        width: Math.min(620, ta.implicitWidth + 76); height: ta.contentHeight + 28; radius: 13
        color: "#F51A0F48"; border.color: genre === "alerte" ? Theme.difficile : genre === "succes" ? Theme.favorable : Theme.bordOr
        opacity: 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.duree(200) } }
        Accessible.role: Accessible.AlertMessage; Accessible.name: ta.text
        Icone { x: 16; anchors.verticalCenter: parent.verticalCenter; nom: avis.genre === "alerte" ? "triangle-alert" : avis.genre === "succes" ? "circle-check" : "info" }
        Texte { id: ta; x: 50; y: 14; width: Math.min(550, implicitWidth + 1) }
        Timer { id: fin; onTriggered: avis.opacity = 0 }
        MouseArea { anchors.fill: parent; onClicked: avis.opacity = 0 }
    }

    // ------------------------------------------------------------------ redimensionnement
    component Bord: MouseArea { property int cotes; enabled: racine.bordee; z: 100; onPressed: racine.startSystemResize(cotes) }
    Bord { cotes: Qt.LeftEdge; width: 6; anchors { left: parent.left; top: parent.top; bottom: parent.bottom; topMargin: 14; bottomMargin: 14 } cursorShape: Qt.SizeHorCursor }
    Bord { cotes: Qt.RightEdge; width: 6; anchors { right: parent.right; top: parent.top; bottom: parent.bottom; topMargin: 14; bottomMargin: 14 } cursorShape: Qt.SizeHorCursor }
    Bord { cotes: Qt.TopEdge; height: 6; anchors { top: parent.top; left: parent.left; right: parent.right; leftMargin: 14; rightMargin: 14 } cursorShape: Qt.SizeVerCursor }
    Bord { cotes: Qt.BottomEdge; height: 6; anchors { bottom: parent.bottom; left: parent.left; right: parent.right; leftMargin: 14; rightMargin: 14 } cursorShape: Qt.SizeVerCursor }
    Bord { cotes: Qt.BottomEdge | Qt.RightEdge; width: 12; height: 12; anchors { bottom: parent.bottom; right: parent.right } cursorShape: Qt.SizeFDiagCursor }
    Bord { cotes: Qt.BottomEdge | Qt.LeftEdge; width: 12; height: 12; anchors { bottom: parent.bottom; left: parent.left } cursorShape: Qt.SizeBDiagCursor }
    Bord { cotes: Qt.TopEdge | Qt.RightEdge; width: 8; height: 8; anchors { top: parent.top; right: parent.right } cursorShape: Qt.SizeBDiagCursor }
    Bord { cotes: Qt.TopEdge | Qt.LeftEdge; width: 12; height: 12; anchors { top: parent.top; left: parent.left } cursorShape: Qt.SizeFDiagCursor }
}

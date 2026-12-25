import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

// Carte du jour et calendrier des cartes passées.
Item {
    id: page
    property int decalage: 0
    property var mois: donnees.calendrier(0)
    property string jour: ""            // vide : aujourd'hui
    property var c: donnees.carteDuJour("")
    readonly property bool present: jour === ""
    function actualiser() { mois = donnees.calendrier(decalage); c = donnees.carteDuJour(jour); notes.text = c.note ?? ""; if (c.nom) carte.retournee = true }
    function voir(j) { noter(); jour = j.aujourdhui ? "" : j.jour; carte.retournee = false; actualiser() }
    function noter() { if (c.jour) donnees.noterJour(c.jour, notes.text) }
    function tirer() { ambiance.jouer("pose"); carte.retournee = false; donnees.tirerCarteDuJour() }
    onDecalageChanged: mois = donnees.calendrier(decalage)
    // Après minuit, la page revient sur le nouveau jour.
    onVisibleChanged: if (visible) actualiser(); else noter()
    Connections {
        target: donnees
        function onJourChange() { page.actualiser() }
        function onPersonneChange() { page.jour = ""; carte.retournee = false; page.actualiser() }
        function onJeuxChange() { page.actualiser() }
    }
    RowLayout {
        anchors.fill: parent; spacing: 12
        Panneau {
            Layout.fillWidth: true; Layout.preferredWidth: 11; Layout.fillHeight: true
            RowLayout {
                anchors { fill: parent; margins: 26 } spacing: 26
                Item {
                    Layout.preferredWidth: Math.min(250, page.width * 0.2); Layout.fillHeight: true
                    Carte {
                        id: carte
                        width: Math.min(parent.width, (parent.height - 60) / 1.6); height: width * 1.6
                        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 6 }
                        image: page.c.image ?? ""; nom: page.c.nom ?? ""; envers: page.c.envers === true; retournee: !!page.c.nom
                    }
                }
                Flickable {
                    Layout.fillWidth: true; Layout.fillHeight: true; contentHeight: col.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: Defilement {}
                    Column {
                        id: col
                        width: parent.width - 14; spacing: 13
                        Texte { width: parent.width; color: Theme.or; text: (page.present ? "Aujourd'hui" : (page.c.jour ?? page.jour).split("-").reverse().join("/")) + (donnees.personne.nom ? ", pour " + donnees.personne.nom : "") }
                        Titre { width: parent.width; font.pixelSize: 30 * Theme.echelle; text: page.c.nom ?? (page.present ? "Votre carte vous attend" : "Aucune carte ce jour-là") }
                        Texte { visible: page.present && !page.c.nom; width: parent.width; lineHeight: 1.25; text: "Prenez un instant, puis tirez une carte. Elle reste la même jusqu'à demain." }
                        Bouton { objectName: "tirerJour"; visible: page.present && !page.c.nom; principal: true; icone: "star"; text: "Tirer ma carte"; onClicked: page.tirer() }
                        Texte { visible: !!page.c.symbolique; width: parent.width; font.italic: true; color: Theme.texteDoux; text: page.c.symbolique ?? "" }
                        Texte { visible: !!page.c.texte; width: parent.width; font.pixelSize: Theme.grand; lineHeight: 1.25; text: page.c.texte ?? "" }
                        Titre { visible: !!page.c.conseil; text: "Conseil du jour" }
                        Texte { visible: !!page.c.conseil; width: parent.width; lineHeight: 1.2; text: page.c.conseil ?? "" }
                        Texte { visible: !!page.c.mots; width: parent.width; color: Theme.champagne; text: page.c.mots ?? "" }
                        Titre { visible: !!page.c.nom; width: parent.width; wrapMode: Text.Wrap; text: "Ce que la journée m'a apporté" }
                        ZoneTexte { id: notes; visible: !!page.c.nom; width: parent.width; height: 100; placeholderText: "Une pensée, un événement, une coïncidence"; onModifiee: page.noter() }
                        Bouton { visible: !!page.c.image; compact: true; icone: "book-open"; text: "Voir la fiche complète"; onClicked: racine.ouvrirCarte(page.c.numero) }
                    }
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.preferredWidth: 9; Layout.fillHeight: true; spacing: 12
            Panneau {
                Layout.fillWidth: true; Layout.fillHeight: true
                ColumnLayout {
                    anchors { fill: parent; margins: 16 } spacing: 9
                    RowLayout {
                        Layout.fillWidth: true
                        BoutonIcone { icone: "chevron-left"; aide: "Mois précédent"; onClicked: page.decalage-- }
                        Titre { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: page.mois.titre }
                        BoutonIcone { icone: "chevron-right"; aide: "Mois suivant"; enabled: page.decalage < 0; onClicked: page.decalage++ }
                    }
                    Row {
                        id: semaine
                        Layout.fillWidth: true
                        Repeater { model: ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]; Texte { required property string modelData; width: semaine.width / 7; horizontalAlignment: Text.AlignHCenter; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: modelData } }
                    }
                    Grid {
                        id: grille
                        Layout.fillWidth: true; Layout.fillHeight: true; columns: 7
                        Repeater {
                            model: page.mois.jours
                            ItemDelegate {
                                id: j
                                required property var modelData
                                readonly property bool choisi: page.present ? modelData.aujourdhui : page.jour === modelData.jour
                                width: grille.width / 7; height: grille.height / (page.mois.jours.length / 7)
                                enabled: modelData.tiree || modelData.aujourdhui
                                onClicked: page.voir(modelData)
                                Accessible.name: modelData.n + (modelData.nom ? ", " + modelData.nom : "")
                                ToolTip.visible: hovered && modelData.nom !== ""; ToolTip.text: modelData.nom
                                contentItem: Item {}
                                background: Rectangle {
                                    anchors.fill: parent; anchors.margins: 2; radius: 8
                                    color: j.choisi ? "#AA5B2FB8" : j.hovered ? "#663F1F8E" : "#55160C3E"
                                    border.color: j.modelData.aujourdhui || j.activeFocus ? Theme.or : Theme.bord
                                    Texte { x: 6; y: 3; font.pixelSize: Theme.petit; color: j.modelData.dedans ? Theme.texte : "#77CFC4EA"; text: j.modelData.n }
                                    Image {
                                        anchors { fill: parent; topMargin: 6; bottomMargin: 5; leftMargin: 18 }
                                        source: j.modelData.image; fillMode: Image.PreserveAspectFit; sourceSize.height: 200; mipmap: true; rotation: j.modelData.envers ? 180 : 0
                                    }
                                }
                            }
                        }
                    }
                    Texte { Layout.fillWidth: true; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: page.mois.nombre ? page.mois.nombre + (page.mois.nombre > 1 ? " cartes tirées ce mois-ci." : " carte tirée ce mois-ci.") : "Aucune carte tirée ce mois-ci." }
                }
            }
            Panneau {
                Layout.fillWidth: true; implicitHeight: rap.height + 28
                Column {
                    id: rap
                    x: 16; y: 14; width: parent.width - 32; spacing: 9
                    RowLayout {
                        width: parent.width; spacing: 10
                        Interrupteur {
                            id: rappel
                            Layout.fillWidth: true
                            text: "Me proposer ma carte chaque jour à"; enabled: donnees.rappelDisponible; checked: donnees.reglages.rappel
                            onToggled: { donnees.programmerRappel(checked, heure.text); checked = Qt.binding(() => donnees.reglages.rappel) }
                        }
                        Champ {
                            id: heure
                            Layout.preferredWidth: 78; enabled: donnees.rappelDisponible; horizontalAlignment: Text.AlignHCenter; maximumLength: 5
                            text: donnees.reglages.heure_rappel; placeholderText: "08:30"; validator: RegularExpressionValidator { regularExpression: /([01]\d|2[0-3]):[0-5]\d/ }
                            onEditingFinished: if (donnees.reglages.rappel && text !== donnees.reglages.heure_rappel) donnees.programmerRappel(true, text)
                        }
                    }
                    Texte { width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: donnees.rappelDisponible ? "Une petite fenêtre s'ouvre à cette heure, même si l'application est fermée. Rien ne tourne en arrière-plan : Windows s'en charge." : "Le rappel utilise le Planificateur de tâches : il n'existe que sous Windows." }
                }
            }
        }
    }
}

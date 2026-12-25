import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property var liste: []
    property var c: ({})
    property int asupprimer: 0
    function actualiser() { liste = donnees.consultations(recherche.text, favoris.checked); if (c.id) c = donnees.consultation(c.id) }
    function choisir(id) { c = donnees.consultation(id); notes.text = c.notes ?? "" }
    Component.onCompleted: actualiser()
    Connections { target: donnees; function onHistoriqueChange() { page.actualiser() } }
    RowLayout {
        anchors.fill: parent; spacing: 12
        ColumnLayout {
            Layout.preferredWidth: page.width * 0.38; Layout.maximumWidth: 470; Layout.fillHeight: true; spacing: 10
            Champ { id: recherche; Layout.fillWidth: true; placeholderText: "Rechercher dans vos consultations"; onTextChanged: page.actualiser() }
            Interrupteur { id: favoris; text: "Favoris uniquement"; onToggled: page.actualiser() }
            ListView {
                id: vue
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 7; model: page.liste
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Defilement {}
                delegate: ItemDelegate {
                    id: l
                    required property var modelData
                    width: ListView.view.width - 10; implicitHeight: cl.implicitHeight + 24
                    onClicked: page.choisir(modelData.id)
                    contentItem: Item {
                        implicitHeight: cl.implicitHeight
                        Column {
                            id: cl
                            width: parent.width - 30; spacing: 4
                            Texte { width: parent.width; maximumLineCount: 2; elide: Text.ElideRight; font.weight: Font.DemiBold; text: l.modelData.question || "Sans question précise" }
                            Texte { width: parent.width; font.pixelSize: Theme.petit; color: Theme.or; text: (l.modelData.personne ? l.modelData.personne + " · " : "") + l.modelData.methode_nom + " · " + l.modelData.domaine }
                            Texte { width: parent.width; maximumLineCount: 1; elide: Text.ElideRight; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: l.modelData.date + " · " + l.modelData.cartes }
                        }
                        Icone { visible: l.modelData.favori; nom: "star"; taille: 17; anchors.right: parent.right }
                    }
                    background: Rectangle { radius: 11; color: page.c.id === l.modelData.id ? "#AA5B2FB8" : l.hovered ? "#663F1F8E" : Theme.verreFonce; border.color: l.activeFocus ? Theme.champagne : Theme.bord }
                }
                Texte {
                    anchors.centerIn: parent; width: parent.width - 40; horizontalAlignment: Text.AlignHCenter; visible: vue.count === 0; color: Theme.texteDoux
                    text: recherche.text || favoris.checked ? "Aucune consultation ne correspond." : donnees.reglages.historique ? "Vos consultations apparaîtront ici après votre premier tirage interprété." : "L'historique est désactivé dans les paramètres."
                }
            }
        }
        Panneau {
            Layout.fillWidth: true; Layout.fillHeight: true
            Texte { visible: !page.c.id; anchors.centerIn: parent; text: "Choisissez une consultation pour la relire."; color: Theme.texteDoux }
            ColumnLayout {
                visible: !!page.c.id; anchors.fill: parent; anchors.margins: 20; spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 3
                        Titre { Layout.fillWidth: true; text: page.c.question || "Sans question précise"; font.pixelSize: 22 * Theme.echelle }
                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; text: (page.c.personne ? "Pour " + page.c.personne + " · " : "") + (page.c.date ?? "") + " · " + (page.c.methode ?? "") }
                    }
                    BoutonIcone { icone: "star"; aide: page.c.favori ? "Retirer des favoris" : "Ajouter aux favoris"; actif: page.c.favori === true; onClicked: donnees.mettreEnFavori(page.c.id, !page.c.favori) }
                    BoutonIcone { icone: "trash-2"; aide: "Supprimer définitivement"; onClicked: { page.asupprimer = page.c.id; confirmation.open() } }
                }
                Flickable {
                    Layout.fillWidth: true; Layout.fillHeight: true; contentHeight: cc.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: Defilement {}
                    Column {
                        id: cc
                        width: parent.width - 14; spacing: 14
                        Rectangle {
                            visible: !!(page.c.suivi && page.c.suivi.id)
                            width: parent.width; height: comp.height + 24; radius: 11; color: "#66503018"; border.color: Theme.bordOr
                            Column {
                                id: comp
                                readonly property var s: page.c.suivi && page.c.suivi.id ? page.c.suivi : ({ communes: [], nouvelles: [], disparues: [] })
                                x: 14; y: 12; width: parent.width - 28; spacing: 7
                                Titre { width: parent.width; text: comp.s.id ? "Comparé au tirage du " + comp.s.date : "" }
                                Texte { width: parent.width; text: comp.s.phrase ?? "" }
                                Texte { width: parent.width; textFormat: Text.StyledText; text: "<b>Reviennent :</b> " + (comp.s.communes.length ? comp.s.communes.map(x => x.nom + (x.deplacee ? " (" + x.avant + " → " + x.apres + ")" : " (même place)")).join(", ") : "aucune carte") }
                                Texte { width: parent.width; textFormat: Text.StyledText; text: "<b>Apparaissent :</b> " + (comp.s.nouvelles.join(", ") || "aucune") }
                                Texte { width: parent.width; textFormat: Text.StyledText; text: "<b>Ne sont plus là :</b> " + (comp.s.disparues.join(", ") || "aucune") }
                                Bouton { compact: true; icone: "history"; text: "Relire le tirage précédent"; onClicked: page.choisir(comp.s.id) }
                            }
                        }
                        Flow {
                            width: parent.width; spacing: 11
                            Repeater {
                                model: page.c.cartes ?? []
                                Column {
                                    id: vg
                                    required property var modelData
                                    width: 82; spacing: 6
                                    Carte { width: 82; image: vg.modelData.image; nom: vg.modelData.nom; envers: vg.modelData.envers }
                                    Texte { width: 82; font.pixelSize: Theme.petit - 1.5; horizontalAlignment: Text.AlignHCenter; maximumLineCount: 2; elide: Text.ElideRight; color: Theme.texteDoux; text: vg.modelData.titre }
                                }
                            }
                        }
                        TextEdit {
                            width: parent.width; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.RichText; color: Theme.texte
                            font { family: Theme.corps; pixelSize: Theme.normal }
                            text: "<style>h2{color:#F7E6BC;font-family:Marcellus;font-size:17px;font-weight:normal}</style>" + (page.c.html ?? "")
                        }
                        Titre { visible: (page.c.echanges ?? []).length > 0; text: "Questions complémentaires" }
                        Repeater { model: page.c.echanges ?? []; Texte { required property var modelData; width: cc.width; textFormat: Text.StyledText; color: modelData.role === "user" ? Theme.champagne : Theme.texte; text: modelData.texte } }
                        Texte { width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: page.c.moteur ?? "" }
                        Titre { text: "Notes personnelles" }
                        ZoneTexte { id: notes; width: parent.width; height: 100; placeholderText: "Ce que vous retenez de ce tirage"; onModifiee: if (page.c.id) donnees.noterConsultation(page.c.id, text) }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 9
                    Bouton { principal: true; icone: "cartes"; text: "Rouvrir et poursuivre"; onClicked: racine.rouvrir(page.c.id) }
                    Bouton { icone: "rotate-ccw"; text: "Reprendre la question"; aide: "Nouveau tirage sur la même question, comparé à celui-ci"; onClicked: racine.reprendre(page.c.id) }
                    BoutonIcone { icone: "download"; aide: "Exporter"; onClicked: { forceActiveFocus(); racine.exporter(page.c.id) } }
                    BoutonIcone { icone: "notebook-pen"; aide: "Écrire au journal"; onClicked: racine.ecrireSur(page.c.id, page.c.question) }
                }
            }
        }
    }
    Dialogue {
        id: confirmation
        titre: "Supprimer cette consultation ?"; texte: "La question, les cartes, la lecture et vos notes seront effacées définitivement."; action: "Supprimer"; danger: true
        onValide: { page.c = {}; donnees.supprimerConsultation(page.asupprimer) }
    }
}

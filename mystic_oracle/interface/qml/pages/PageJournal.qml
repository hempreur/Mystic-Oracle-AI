import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property var liste: []
    property int courant: 0
    property int consultationLiee: 0
    property string questionLiee: ""
    property string humeur: ""
    property var avant: ({ titre: "", texte: "", humeur: "" })
    readonly property bool modifie: titre.text !== avant.titre || texte.text !== avant.texte || humeur !== avant.humeur
    function actualiser() { liste = donnees.pagesJournal(recherche.text) }
    function poser(id, t, x, h, lien, question) {
        courant = id; consultationLiee = lien; questionLiee = question; humeur = h; titre.text = t; texte.text = x
        avant = { titre: t, texte: x, humeur: h }
    }
    function enregistrer() {
        if (!modifie || !titre.text.trim() && !texte.text.trim()) return
        var t = titre.text.trim() || "Sans titre"
        courant = donnees.ecrireJournal(courant, t, texte.text, humeur, consultationLiee)
        titre.text = t; avant = { titre: t, texte: texte.text, humeur: humeur }
    }
    function charger(p) { enregistrer(); poser(p.id, p.titre, p.texte, p.humeur, p.consultation, p.question) }
    function nouvelle(consultation, question) { enregistrer(); poser(0, "", "", "", consultation || 0, question || ""); titre.forceActiveFocus() }
    Component.onCompleted: actualiser()
    onVisibleChanged: if (!visible) enregistrer()
    Connections { target: donnees; function onJournalChange() { page.actualiser() } }
    Connections { target: racine; function onClosing() { page.enregistrer() } }
    RowLayout {
        anchors.fill: parent; spacing: 12
        ColumnLayout {
            Layout.preferredWidth: page.width * 0.34; Layout.maximumWidth: 400; Layout.fillHeight: true; spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Champ { id: recherche; Layout.fillWidth: true; placeholderText: "Rechercher dans le journal"; onTextChanged: page.actualiser() }
                BoutonIcone { icone: "plus"; aide: "Nouvelle page"; onClicked: page.nouvelle() }
            }
            ListView {
                id: vue
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 7; model: page.liste; boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Defilement {}
                delegate: ItemDelegate {
                    id: l
                    required property var modelData
                    width: ListView.view.width - 10; implicitHeight: 62
                    onClicked: page.charger(modelData)
                    contentItem: Column {
                        spacing: 4
                        Texte { width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.DemiBold; text: l.modelData.titre }
                        Texte { width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: l.modelData.date + (l.modelData.humeur ? " · " + l.modelData.humeur : "") }
                    }
                    background: Rectangle { radius: 11; color: page.courant === l.modelData.id ? "#AA5B2FB8" : l.hovered ? "#663F1F8E" : Theme.verreFonce; border.color: l.activeFocus ? Theme.champagne : Theme.bord }
                }
                Texte { anchors.centerIn: parent; visible: vue.count === 0; width: parent.width - 30; horizontalAlignment: Text.AlignHCenter; color: Theme.texteDoux; text: recherche.text ? "Aucune page ne correspond." : "Votre journal est vide. Écrivez une première page à droite." }
            }
        }
        Panneau {
            Layout.fillWidth: true; Layout.fillHeight: true
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 20; spacing: 12
                Champ { id: titre; Layout.fillWidth: true; implicitHeight: 46; font.family: Theme.titre; font.pixelSize: 20 * Theme.echelle; placeholderText: "Titre de la page"; maximumLength: 200 }
                Flow {
                    Layout.fillWidth: true; spacing: 6
                    Texte { text: "Humeur"; color: Theme.texteDoux; height: 32; verticalAlignment: Text.AlignVCenter }
                    Repeater { model: ["Sereine", "Confiante", "Curieuse", "Hésitante", "Fatiguée", "Triste"]; Bouton { required property string modelData; compact: true; text: modelData; principal: page.humeur === modelData; onClicked: page.humeur = page.humeur === modelData ? "" : modelData } }
                }
                Texte {
                    visible: page.consultationLiee > 0; Layout.fillWidth: true; color: Theme.or; text: "À propos du tirage : " + (page.questionLiee || "sans question précise")
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { page.enregistrer(); racine.rouvrir(page.consultationLiee) } }
                }
                ZoneTexte { id: texte; Layout.fillWidth: true; Layout.fillHeight: true; placeholderText: "Vos observations, vos ressentis, ce que vous voulez vous rappeler" }
                RowLayout {
                    Layout.fillWidth: true
                    Bouton { principal: true; icone: "save"; text: "Enregistrer"; enabled: page.modifie; onClicked: page.enregistrer() }
                    Item { Layout.fillWidth: true }
                    Bouton { danger: true; discret: true; icone: "trash-2"; text: "Supprimer cette page"; visible: page.courant > 0; onClicked: conf.open() }
                }
            }
        }
    }
    Dialogue { id: conf; titre: "Supprimer cette page ?"; texte: "Elle sera effacée définitivement."; action: "Supprimer"; danger: true; onValide: { var n = page.courant; page.poser(0, "", "", "", 0, ""); donnees.supprimerPage(n) } }
}

import QtQuick
import QtQuick.Controls.Basic

Popup {
    id: d
    property string titre: ""
    property string texte: ""
    property string action: "Confirmer"
    property bool danger: false
    signal valide()
    default property alias contenu: zone.data
    parent: Overlay.overlay; anchors.centerIn: parent
    modal: true; focus: true; width: 440; padding: 24
    background: Rectangle { radius: 16; color: "#F7160C40"; border.color: Theme.bordOr }
    Overlay.modal: Rectangle { color: "#99060318" }
    contentItem: Column {
        spacing: 16
        Titre { width: parent.width; text: d.titre; font.pixelSize: 21 * Theme.echelle }
        Texte { width: parent.width; visible: text !== ""; text: d.texte; lineHeight: 1.2 }
        Column { id: zone; width: parent.width; spacing: 12; visible: children.length > 0 }
        Row {
            anchors.right: parent.right; spacing: 10
            Bouton { text: "Annuler"; discret: true; onClicked: d.close() }
            Bouton { text: d.action; principal: !d.danger; danger: d.danger; onClicked: { d.close(); d.valide() } }
        }
    }
}

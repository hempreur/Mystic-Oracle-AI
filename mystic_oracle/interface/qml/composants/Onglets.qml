import QtQuick
import QtQuick.Controls.Basic

// Rangée d'onglets : model = [{id, nom}], valeur = identifiant actif.
Rectangle {
    id: r
    property var model: []
    property string valeur: ""
    property real hauteur: 38
    signal choisi(string id)
    height: hauteur; radius: 10
    color: Theme.verreFonce
    border.color: Theme.bord
    Row {
        anchors.fill: parent; anchors.margins: 2
        Repeater {
            model: r.model
            Button {
                id: o
                required property var modelData
                readonly property bool actif: r.valeur === modelData.id
                width: (r.width - 4) / r.model.length; height: parent.height
                hoverEnabled: true
                text: modelData.nom
                onClicked: r.choisi(modelData.id)
                contentItem: Text {
                    text: o.modelData.nom; color: Theme.texte; elide: Text.ElideRight
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    font { family: Theme.corps; pixelSize: Theme.normal; weight: o.actif ? Font.Bold : Font.Normal }
                }
                background: Rectangle {
                    radius: 8
                    color: o.hovered && !o.actif ? "#337A3FE0" : "transparent"
                    border.width: o.actif || o.activeFocus ? 1 : 0
                    border.color: o.activeFocus ? Theme.champagne : "#C9A0FF"
                    gradient: o.actif ? actifG : null
                    Gradient { id: actifG
                        GradientStop { position: 0; color: "#8F4CE8" }
                        GradientStop { position: 1; color: "#4C1FA0" } }
                }
            }
        }
    }
}

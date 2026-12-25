import QtQuick
import QtQuick.Controls.Basic

Button {
    id: b
    property string icone
    property string aide: ""
    property bool actif: false
    property bool claire: false
    property color survol: "#44A97BFF"
    implicitWidth: 34; implicitHeight: 34
    hoverEnabled: true
    opacity: enabled ? 1 : 0.4
    Accessible.name: aide
    ToolTip.visible: hovered && aide !== ""; ToolTip.text: aide; ToolTip.delay: 500
    contentItem: Item { Icone { anchors.centerIn: parent; nom: b.icone; claire: b.claire; taille: 18 } }
    background: Rectangle {
        radius: 9
        color: b.hovered ? b.survol : b.actif ? "#667A3FE0" : "transparent"
        border.width: b.activeFocus ? 2 : 0; border.color: Theme.champagne
    }
}

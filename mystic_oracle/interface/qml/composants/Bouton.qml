import QtQuick
import QtQuick.Controls.Basic

Button {
    id: b
    property string icone: ""
    property bool principal: false
    property bool danger: false
    property bool discret: false
    property bool compact: false
    property string aide: ""
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    implicitHeight: compact ? 32 : 42
    leftPadding: compact ? 12 : 18; rightPadding: leftPadding
    opacity: enabled ? 1 : 0.42
    Accessible.name: text || aide
    ToolTip.visible: hovered && aide !== ""
    ToolTip.text: aide
    ToolTip.delay: 500
    contentItem: Row {
        spacing: 9
        anchors.centerIn: parent
        Icone {
            nom: b.icone; visible: b.icone !== ""
            taille: b.compact ? 16 : 20
            claire: b.principal
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: b.text
            visible: text !== ""
            color: b.danger ? Theme.difficile : Theme.texte
            font { family: Theme.corps; pixelSize: b.compact ? Theme.petit + 0.5 : Theme.normal + 0.5; weight: b.principal ? Font.Bold : Font.DemiBold }
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding
    background: Rectangle {
        radius: b.compact ? 9 : 12
        color: b.discret && !b.hovered ? "transparent" : b.principal ? "transparent" : b.hovered ? "#5A3A1F8A" : Theme.verreFonce
        border.width: b.activeFocus ? 2 : b.discret ? 0 : 1
        border.color: b.activeFocus ? Theme.champagne : b.principal ? "#D9B8FF" : b.hovered ? Theme.or : Theme.bordOr
        Behavior on color { ColorAnimation { duration: Theme.duree(120) } }
        Rectangle {
            visible: b.principal
            anchors.fill: parent; anchors.margins: 1
            radius: parent.radius - 1
            gradient: Gradient {
                GradientStop { position: 0; color: b.hovered ? "#B274FF" : "#9A55F2" }
                GradientStop { position: 0.55; color: "#6A2BD0" }
                GradientStop { position: 1; color: "#4A1A9E" }
            }
        }
    }
    scale: down ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: Theme.duree(90) } }
}

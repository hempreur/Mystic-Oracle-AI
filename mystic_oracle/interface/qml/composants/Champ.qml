import QtQuick
import QtQuick.Controls.Basic

TextField {
    id: c
    color: Theme.texte
    placeholderTextColor: "#A99CCB"
    selectionColor: Theme.violet
    font { family: Theme.corps; pixelSize: Theme.normal + 0.5 }
    leftPadding: 14; rightPadding: 14
    implicitHeight: 38
    Accessible.name: placeholderText
    background: Rectangle {
        radius: 10
        color: "#99150C3C"
        border.width: c.activeFocus ? 1.5 : 1
        border.color: c.activeFocus ? Theme.or : Theme.bord
    }
}

import QtQuick
import QtQuick.Controls.Basic

Switch {
    id: s
    font { family: Theme.corps; pixelSize: Theme.normal }
    spacing: 12; padding: 0
    indicator: Rectangle {
        x: 0; anchors.verticalCenter: parent.verticalCenter
        width: 42; height: 23; radius: 12
        color: s.checked ? Theme.violet : "#99150C3C"
        border.width: s.activeFocus ? 2 : 1
        border.color: s.activeFocus ? Theme.champagne : s.checked ? "#D9B8FF" : Theme.bord
        Rectangle {
            width: 17; height: 17; radius: 9; y: 3; x: s.checked ? 22 : 3
            color: s.checked ? Theme.champagne : Theme.texteDoux
            Behavior on x { NumberAnimation { duration: Theme.duree(140) } }
        }
    }
    contentItem: Text { leftPadding: 54; text: s.text; color: Theme.texte; font: s.font; wrapMode: Text.Wrap; verticalAlignment: Text.AlignVCenter }
}

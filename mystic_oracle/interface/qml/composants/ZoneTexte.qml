import QtQuick
import QtQuick.Controls.Basic

ScrollView {
    id: v
    property alias text: zone.text
    property alias placeholderText: zone.placeholderText
    property alias zone: zone
    signal modifiee()
    clip: true
    background: Rectangle {
        radius: 10; color: "#99150C3C"
        border.width: zone.activeFocus ? 1.5 : 1
        border.color: zone.activeFocus ? Theme.or : Theme.bord
    }
    TextArea {
        id: zone
        color: Theme.texte
        placeholderTextColor: "#A99CCB"
        selectionColor: Theme.violet
        font { family: Theme.corps; pixelSize: Theme.normal + 0.5 }
        wrapMode: TextArea.Wrap
        padding: 12
        Accessible.name: placeholderText
        onActiveFocusChanged: if (!activeFocus) v.modifiee()
    }
}

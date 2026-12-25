import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: s
    textRole: "nom"; valueRole: "id"
    implicitHeight: 38; implicitWidth: 220
    font { family: Theme.corps; pixelSize: Theme.normal }
    function choisir(valeur) { currentIndex = indexOfValue(valeur) }
    contentItem: Text {
        leftPadding: 14; rightPadding: 30
        text: s.displayText; color: Theme.texte; font: s.font
        elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter
    }
    indicator: Icone { nom: "chevron-down"; taille: 16; x: s.width - 26; anchors.verticalCenter: parent.verticalCenter }
    background: Rectangle { radius: 10; color: "#99150C3C"; border.width: s.activeFocus ? 1.5 : 1; border.color: s.activeFocus || s.hovered ? Theme.or : Theme.bord }
    delegate: ItemDelegate {
        id: d
        required property var modelData
        required property int index
        width: s.width; height: 34
        highlighted: s.highlightedIndex === index
        contentItem: Text { text: d.modelData[s.textRole] ?? ""; color: Theme.texte; font: s.font; elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter }
        background: Rectangle { radius: 7; color: d.highlighted ? "#887A3FE0" : "transparent" }
    }
    popup: Popup {
        y: s.height + 4; width: s.width; padding: 5
        implicitHeight: Math.min(contentItem.implicitHeight + 10, 330)
        contentItem: ListView { clip: true; implicitHeight: contentHeight; model: s.popup.visible ? s.delegateModel : null; currentIndex: s.highlightedIndex; ScrollBar.vertical: Defilement {} }
        background: Rectangle { radius: 10; color: "#F51A0F45"; border.color: Theme.bordOr }
    }
}

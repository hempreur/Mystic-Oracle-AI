import QtQuick
import QtQuick.Controls.Basic

Slider {
    id: s
    implicitWidth: 300; implicitHeight: 28
    background: Rectangle {
        x: s.leftPadding; y: s.height / 2 - 3; width: s.availableWidth; height: 6; radius: 3
        color: "#99150C3C"; border.color: Theme.bord
        Rectangle { width: s.visualPosition * parent.width; height: 6; radius: 3; color: Theme.violet }
    }
    handle: Rectangle {
        x: s.leftPadding + s.visualPosition * (s.availableWidth - 18); y: s.height / 2 - 9
        width: 18; height: 18; radius: 9; color: Theme.champagne
        border { width: s.activeFocus ? 3 : 1; color: s.activeFocus ? Theme.violetClair : Theme.or }
    }
}

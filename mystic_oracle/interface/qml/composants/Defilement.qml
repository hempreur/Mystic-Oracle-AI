import QtQuick
import QtQuick.Controls.Basic

ScrollBar {
    id: d
    minimumSize: 0.08
    visible: size < 0.999
    contentItem: Rectangle { implicitWidth: 5; implicitHeight: 5; radius: 3; color: d.pressed ? Theme.or : "#88B58CFF"; opacity: d.active || d.hovered ? 1 : 0.45 }
}

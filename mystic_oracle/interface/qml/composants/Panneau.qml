import QtQuick

// Panneau de verre : fond translucide, bord lumineux et léger reflet en haut.
Rectangle {
    property bool dore: false
    property real opacite: 1.0
    radius: 14
    color: Qt.alpha(Theme.verreFonce, Theme.verreFonce.a * opacite)
    border.width: 1
    border.color: dore ? Theme.bordOr : Theme.bord
    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
        height: Math.min(parent.height / 2, 46)
        radius: parent.radius - 1
        gradient: Gradient {
            GradientStop { position: 0; color: "#1FFFFFFF" }
            GradientStop { position: 1; color: "#00FFFFFF" }
        }
    }
}

import QtQuick
import QtQuick.Controls.Basic
import "composants"

// Petite fenêtre ouverte par Windows à l'heure choisie.
ApplicationWindow {
    id: f
    title: "Carte du jour"
    width: 390; height: 176
    x: Screen.virtualX + Screen.desktopAvailableWidth - width - 18
    y: Screen.virtualY + Screen.desktopAvailableHeight - height - 18
    visible: true
    color: "transparent"
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    Rectangle {
        anchors.fill: parent; radius: 16; border.color: Theme.bordOr
        gradient: Gradient { GradientStop { position: 0; color: "#F2261459" } GradientStop { position: 1; color: "#F20B0629" } }
        Image { id: dos; x: 18; anchors.verticalCenter: parent.verticalCenter; width: 78; height: 125; source: dosCarte; sourceSize.width: 200; mipmap: true }
        Column {
            anchors { left: dos.right; leftMargin: 18; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
            spacing: 11
            Titre { width: parent.width; text: prenom ? "Bonjour " + prenom : "Bonjour"; font.pixelSize: 21; elide: Text.ElideRight; wrapMode: Text.NoWrap }
            Texte { width: parent.width; text: "Votre carte du jour vous attend." }
            Row {
                spacing: 8
                Bouton { compact: true; principal: true; text: "Découvrir"; onClicked: rappel.decouvrir() }
                Bouton { compact: true; text: "Dans une heure"; onClicked: { f.hide(); attente.start() } }
            }
        }
        BoutonIcone { icone: "x"; claire: true; aide: "Pas aujourd'hui"; anchors { right: parent.right; top: parent.top; margins: 4 } onClicked: Qt.quit() }
    }
    Timer { id: attente; interval: 3600000; onTriggered: if (rappel.encoreUtile()) f.show(); else Qt.quit() }
}

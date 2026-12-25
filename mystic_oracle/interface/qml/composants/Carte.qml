import QtQuick

// Carte à deux faces, avec retournement en trois dimensions.
Item {
    id: c
    property string image: ""
    property string dos: donnees.jeuActif.dos
    property bool retournee: true
    property bool envers: false
    property string nom: ""
    property bool lumineuse: false
    width: 120; height: width * 1.6

    Rectangle {
        anchors.fill: parent; anchors.margins: -3
        radius: c.width * 0.0625 + 3
        color: "transparent"
        border { width: 3; color: Theme.champagne }
        opacity: c.lumineuse ? 0.95 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.duree(200) } }
    }
    Rectangle { x: c.width * 0.03; y: c.width * 0.05; width: c.width; height: c.height; radius: c.width * 0.07; color: "#000"; opacity: 0.32 }
    Flipable {
        id: f
        anchors.fill: parent
        property real angle: c.retournee ? 180 : 0
        Behavior on angle { NumberAnimation { duration: Theme.duree(720); easing.type: Easing.InOutCubic } }
        transform: Rotation { origin { x: f.width / 2; y: f.height / 2 } axis { x: 0; y: 1; z: 0 } angle: f.angle }
        front: Image {
            anchors.fill: parent; source: c.dos; mipmap: true; asynchronous: false
            Rectangle { anchors.fill: parent; visible: parent.status !== Image.Ready; radius: 8; color: "#1F1A5C"; border { width: 2; color: Theme.or } }
        }
        back: Item {
            anchors.fill: parent
            Image { id: face; anchors.fill: parent; source: c.image; mipmap: true; rotation: c.envers ? 180 : 0; fillMode: Image.PreserveAspectFit }
            // Jeu importé sans illustration : la carte reste lisible.
            Rectangle {
                anchors.fill: parent; visible: face.status !== Image.Ready
                radius: 8; color: "#F3E3BC"; border { width: 2; color: "#8A6430" }
                Text { anchors { fill: parent; margins: 6 } text: c.nom; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font { family: Theme.titre; pixelSize: Math.max(9, c.width * 0.13) } color: "#2A1808" }
            }
        }
    }
}

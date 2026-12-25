import QtQuick

// Mélange et coupe du jeu. L'animation accompagne l'opération réelle, déjà effectuée par le moteur.
Item {
    id: p
    property real largeurCarte: 110
    property bool enCours: seqM.running || seqC.running
    property real ecart: 0
    property real coupe: 0
    signal fini()
    visible: enCours
    function melanger() { ambiance.jouer("melange"); if (!Theme.animations) { fini(); return } seqM.restart() }
    function couper() { ambiance.jouer("pose"); if (!Theme.animations) { fini(); return } seqC.restart() }
    Repeater {
        model: 18
        Image {
            required property int index
            readonly property int cote: index % 2 ? 1 : -1
            readonly property bool haut: index >= 9
            source: donnees.jeuActif.dos
            sourceSize.width: 260; mipmap: true
            width: p.largeurCarte; height: width * 1.6
            x: p.width / 2 - width / 2 + cote * p.ecart * (70 + (index * 37) % 90) + (haut ? 1 : -1) * p.coupe * width * 0.62 - index * 0.5
            y: p.height / 2 - height / 2 + p.ecart * (((index * 53) % 70) - 35) - index * 0.8 - (haut ? Math.sin(p.coupe * Math.PI) * 40 : 0)
            rotation: cote * p.ecart * ((index * 29) % 26)
            z: p.coupe > 0.5 && !haut ? 20 + index : index
        }
    }
    SequentialAnimation {
        id: seqM
        loops: 1
        SequentialAnimation {
            loops: 3
            NumberAnimation { target: p; property: "ecart"; from: 0; to: 1; duration: 230; easing.type: Easing.OutCubic }
            NumberAnimation { target: p; property: "ecart"; to: 0; duration: 230; easing.type: Easing.InCubic }
        }
        onFinished: p.fini()
    }
    SequentialAnimation {
        id: seqC
        NumberAnimation { target: p; property: "coupe"; from: 0; to: 1; duration: 420; easing.type: Easing.InOutCubic }
        PauseAnimation { duration: 160 }
        NumberAnimation { target: p; property: "coupe"; to: 0; duration: 420; easing.type: Easing.InOutCubic }
        onFinished: p.fini()
    }
}

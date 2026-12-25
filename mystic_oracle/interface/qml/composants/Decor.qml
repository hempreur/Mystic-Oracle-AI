import QtQuick

// Décor de saison : une teinte légère et quelques particules lentes. Tout s'arrête sans animations.
Item {
    id: d
    property string saison: "aucun"
    property bool anime: true
    readonly property var reglages: ({
        printemps: { teinte: "#FF9CCB", couleurs: ["#F7B9D7", "#FFD9EA", "#E99CC4"], forme: "petale", sens: 1 },
        ete: { teinte: "#FFC65C", couleurs: ["#FFE39A", "#FFD36B", "#FFF1C4"], forme: "point", sens: -1 },
        automne: { teinte: "#F08A3C", couleurs: ["#E58A3A", "#C9542B", "#E8B64C"], forme: "feuille", sens: 1 },
        hiver: { teinte: "#8CC8FF", couleurs: ["#FFFFFF", "#DCEEFF", "#BFDFFF"], forme: "point", sens: 1 },
        etoiles: { teinte: "#8C7BFF", couleurs: ["#FFFFFF", "#F7E6BC", "#D9C7FF"], forme: "etoile", sens: 0 }
    })
    readonly property var r: reglages[saison] ?? null
    visible: r !== null
    clip: true
    Rectangle {
        anchors.fill: parent; radius: 16; opacity: 0.13
        gradient: Gradient {
            GradientStop { position: 0; color: d.r ? d.r.teinte : "transparent" }
            GradientStop { position: 0.55; color: "transparent" }
        }
    }
    Repeater {
        model: d.r ? 16 : 0
        Rectangle {
            id: g
            required property int index
            readonly property real hasard: (index * 0.6180339) % 1
            readonly property real autre: (index * 0.7548777) % 1
            readonly property bool plat: d.r !== null && (d.r.forme === "petale" || d.r.forme === "feuille")
            readonly property int periode: 15000 + autre * 14000
            property real t: autre
            width: plat ? 13 + hasard * 9 : 2 + hasard * 4; height: plat ? width * 0.62 : width
            radius: width / 2
            topLeftRadius: plat ? 1 : radius; bottomRightRadius: plat ? 1 : radius
            color: d.r ? d.r.couleurs[index % 3] : "transparent"
            opacity: !d.r ? 0 : d.r.sens === 0 ? 0.15 + 0.6 * Math.abs(Math.sin(Math.PI * (t * 3 + hasard))) : (plat ? 0.85 : 0.6) * Math.min(1, 5 * t, 5 * (1 - t))
            x: hasard * d.width + (d.r && d.r.sens !== 0 ? Math.sin(t * 6.28 + index) * 34 : 0)
            y: !d.r || d.r.sens === 0 ? autre * d.height : (d.r.sens > 0 ? t : 1 - t) * d.height
            rotation: plat ? t * 540 + index * 40 : 0
            // Chaque particule part d'un point différent de sa course, puis la répète.
            SequentialAnimation on t {
                running: d.visible && d.anime; loops: Animation.Infinite
                NumberAnimation { from: g.autre; to: 1; duration: Math.max(1, g.periode * (1 - g.autre)) }
                NumberAnimation { from: 0; to: g.autre; duration: Math.max(1, g.periode * g.autre) }
            }
        }
    }
}

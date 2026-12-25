pragma Singleton
import QtQuick

QtObject {
    readonly property color nuit: "#0A0722"
    readonly property color encre: "#130B34"
    readonly property color violet: "#7A3FE0"
    readonly property color violetClair: "#B58CFF"
    readonly property color or: "#E8C27A"
    readonly property color champagne: "#F7E6BC"
    readonly property color texte: "#F6F1FF"
    readonly property color texteDoux: "#CFC4EA"
    readonly property color bord: "#55A98BEA"
    readonly property color bordOr: "#88E8C27A"
    readonly property color verre: "#66200F4E"
    readonly property color verreFonce: "#A6120A34"
    readonly property color favorable: "#8FE3B0"
    readonly property color difficile: "#FFB39A"
    readonly property string titre: "Marcellus"
    readonly property string corps: "Mulish"
    // Réglages reçus de la fenêtre principale.
    property real echelle: 1.0
    property bool animations: true
    readonly property real petit: 12 * echelle
    readonly property real normal: 13.5 * echelle
    readonly property real grand: 16 * echelle
    function duree(ms) { return animations ? ms : 0 }
}

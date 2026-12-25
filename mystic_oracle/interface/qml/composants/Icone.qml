import QtQuick

Image {
    property string nom: ""
    property bool claire: false
    property real taille: 20
    width: taille; height: taille
    sourceSize: Qt.size(taille * 2, taille * 2)
    source: nom ? ressources + "/icones/" + nom + (claire ? "-clair" : "") + ".svg" : ""
    fillMode: Image.PreserveAspectFit
}

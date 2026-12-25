import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Rubriques de l'interprétation, affichées au fil de la rédaction.
Flickable {
    id: f
    signal agrandir(int numero)
    property bool suivre: true
    contentHeight: flux.height + 16
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: Defilement {}
    onMovementStarted: suivre = false
    // Une fois la lecture terminée, on revient au début pour la lire dans l'ordre.
    Connections { target: consultation; function onLectureChange() { if (consultation.etat === "repos" && f.suivre && f.contentY > 0) { f.suivre = false; retour.restart() } } }
    NumberAnimation { id: retour; target: f; property: "contentY"; to: 0; duration: Theme.duree(600); easing.type: Easing.InOutCubic }
    onContentHeightChanged: if (suivre && consultation.etat === "interpretation") contentY = Math.max(0, contentHeight - height)
    readonly property var icones: ({ reponse: "sparkles", cartes: "layers", personnel: "users", associations: "link", situation: "compass", favorables: "check",
        vigilance: "triangle-alert", evolution: "arrow-right", temporalite: "history", conseils: "lightbulb", synthese: "star", soutien: "heart", autre: "sparkles" })
    function illustration(numero) {
        var l = consultation.tirage.cartes
        for (var i = 0; i < l.length; i++) if (l[i].numero === numero) return l[i]
        return null
    }
    Flow {
        id: flux
        width: f.width - 12
        spacing: 8
        Repeater {
            model: consultation.lecture
            Item {
                id: r
                required property string cle
                required property string titre
                required property string texte
                required property int numero
                required property bool demi
                readonly property var carte: numero ? f.illustration(numero) : null
                width: demi ? (flux.width - 8) / 2 : flux.width
                height: cle === "carte" ? ligne.height : (entete.visible ? entete.height + 4 : 0) + (boite.visible ? boite.height : 0)
                opacity: 0
                NumberAnimation on opacity { to: 1; duration: Theme.duree(420) + 1 }
                Row {
                    id: entete
                    visible: r.titre !== ""
                    x: 4; spacing: 9; height: Math.max(20, t.height) + 4
                    Icone { nom: f.icones[r.cle] ?? "sparkles"; taille: 18; anchors.verticalCenter: parent.verticalCenter }
                    Titre { id: t; text: r.titre; width: r.width - 36; font.pixelSize: (r.demi ? 14.5 : 16.5) * Theme.echelle; anchors.verticalCenter: parent.verticalCenter }
                }
                Rectangle {
                    id: boite
                    visible: r.cle !== "carte" && r.texte !== ""
                    y: entete.height + 4
                    width: parent.width; height: corps.implicitHeight + 20; radius: 11
                    color: r.cle === "synthese" ? "#66503018" : "#80160C3E"
                    border { width: 1; color: r.cle === "synthese" || r.cle === "reponse" ? Theme.bordOr : Theme.bord }
                    TextEdit {
                        id: corps
                        x: 12; y: 10; width: parent.width - 24
                        text: r.texte; textFormat: TextEdit.RichText; wrapMode: TextEdit.Wrap
                        readOnly: true; selectByMouse: true; selectionColor: Theme.violet
                        color: r.cle === "synthese" ? Theme.champagne : Theme.texte
                        font { family: Theme.corps; pixelSize: Theme.normal }
                    }
                }
                Row {
                    id: ligne
                    visible: r.cle === "carte"
                    x: 4; spacing: 12
                    height: Math.max(vignette.visible ? vignette.height : 0, texteCarte.implicitHeight) + 6
                    Image {
                        id: vignette
                        visible: r.carte !== null
                        source: r.carte ? r.carte.image : ""
                        width: 46; height: 74; sourceSize.width: 138; mipmap: true
                        rotation: r.carte && r.carte.envers ? 180 : 0
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: f.agrandir(r.numero) }
                    }
                    TextEdit {
                        id: texteCarte
                        width: r.width - (vignette.visible ? 66 : 8)
                        text: r.texte; textFormat: TextEdit.RichText; wrapMode: TextEdit.Wrap
                        readOnly: true; selectByMouse: true; selectionColor: Theme.violet
                        color: Theme.texte
                        font { family: Theme.corps; pixelSize: Theme.normal - 0.3 }
                    }
                }
            }
        }
    }
}

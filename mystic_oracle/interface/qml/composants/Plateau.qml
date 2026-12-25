import QtQuick
import QtQuick.Controls.Basic

// Plateau de tirage : emplacements de la méthode, cartes posées, compléments et liens.
Item {
    id: p
    property var positions: []
    property var surbrillance: []       // numéros mis en évidence
    property int selection: 0           // emplacement sélectionné
    readonly property bool toutesVisibles: { var n = cartes.count; bascule; for (var i = 0; i < n; i++) if (!cartes.get(i).ouverte) return false; return n > 0 }
    property int bascule: 0
    readonly property alias nombre: cartes.count
    property point prochainDepart: Qt.point(width / 2, height)
    signal agrandir(var carte)

    readonly property var limites: {
        var a = { x0: 0, x1: 0, y0: 0, y1: 0 }
        for (var i = 0; i < positions.length; i++) {
            var q = positions[i]
            if (i === 0) { a.x0 = a.x1 = q.x; a.y0 = a.y1 = q.y }
            a.x0 = Math.min(a.x0, q.x); a.x1 = Math.max(a.x1, q.x); a.y0 = Math.min(a.y0, q.y); a.y1 = Math.max(a.y1, q.y)
        }
        return a
    }
    readonly property bool deuxLignes: positions.length > 5 && positions.some(q => (q.court || q.titre).length > 13)
    readonly property real etiquette: positions.length > 13 ? 0 : deuxLignes ? 37 : 25
    readonly property real largeurCarte: {
        var l = limites, dx = l.x1 - l.x0, dy = l.y1 - l.y0
        var parLargeur = (width - 24) / (dx * 1.2 + 1)
        var parHauteur = (height - 8 - etiquette * (dy + 1)) / ((dy * 1.05 + 1) * 1.6)
        return Math.max(26, Math.min(parLargeur, parHauteur, 190))
    }
    readonly property real hauteurCarte: largeurCarte * 1.6
    function coinX(x) { return width / 2 + (x - (limites.x0 + limites.x1) / 2) * largeurCarte * 1.2 - largeurCarte / 2 }
    function coinY(y) {
        var pas = hauteurCarte * 1.05 + etiquette, l = limites
        var total = (l.y1 - l.y0) * pas + hauteurCarte + etiquette
        return (height - total) / 2 + (y - l.y0) * pas
    }

    ListModel { id: cartes }
    function vider() { cartes.clear(); surbrillance = []; selection = 0; bascule++ }
    // Les cartes déjà posées sont conservées : seules les nouvelles sont animées.
    function synchroniser(liste, ouvertes) {
        while (cartes.count > liste.length) cartes.remove(cartes.count - 1)
        for (var i = 0; i < liste.length; i++) {
            var c = liste[i]
            if (i < cartes.count) { cartes.setProperty(i, "titre", c.titre); continue }
            cartes.append({ numero: c.numero, nom: c.nom, image: c.image, envers: c.envers, position: c.position, nature: c.nature,
                            titre: c.titre, px: c.x, py: c.y, departX: prochainDepart.x, departY: prochainDepart.y,
                            ouverte: ouvertes || c.nature === "theme", immediate: ouvertes })
            if (!ouvertes && c.nature !== "theme") ambiance.jouer("pose")
            if (c.nature === "complementaire" || c.nature === "recouvrement") ouvrirPlusTard.restart()
        }
        bascule++
    }
    function retourner() { suite.i = 0; suite.start() }
    Timer {
        id: suite
        property int i: 0
        interval: Math.max(1, Theme.duree(cartes.count > 12 ? 70 : 170)); repeat: true; triggeredOnStart: true
        onTriggered: {
            while (i < cartes.count && cartes.get(i).ouverte) i++
            if (i < cartes.count) { cartes.setProperty(i, "ouverte", true); i++; p.bascule++; ambiance.jouer("retourne") }
            if (i >= cartes.count) stop()
        }
    }
    Timer {
        id: ouvrirPlusTard
        interval: Theme.duree(650) + 1
        onTriggered: {
            for (var i = 0; i < cartes.count; i++) if (cartes.get(i).nature !== "principale") cartes.setProperty(i, "ouverte", true)
            p.bascule++
        }
    }

    // Emplacements vides
    Repeater {
        model: p.positions
        Item {
            required property var modelData
            x: p.coinX(modelData.x); y: p.coinY(modelData.y)
            width: p.largeurCarte; height: p.hauteurCarte + p.etiquette
            Rectangle {
                width: parent.width; height: p.hauteurCarte; radius: 9
                color: "#33150B40"; border { width: 1; color: Theme.bordOr }
                Text {
                    anchors.centerIn: parent; text: modelData.n
                    font { family: Theme.titre; pixelSize: Math.max(12, p.largeurCarte * 0.32) }
                    color: Theme.or; opacity: 0.65
                }
            }
            Rectangle {
                visible: p.etiquette > 0
                anchors.horizontalCenter: parent.horizontalCenter
                y: p.hauteurCarte + 3
                width: p.deuxLignes ? Math.max(p.largeurCarte * 1.18, p.positions.length > 10 ? 92 : 0) : Math.min(mesure.advanceWidth + 18, p.largeurCarte * 1.19); height: p.etiquette - 5; radius: 7
                color: Theme.verreFonce; border.color: p.selection === modelData.n ? Theme.champagne : Theme.bord
                TextMetrics { id: mesure; font: legende.font; text: legende.text }
                Text {
                    id: legende
                    anchors { fill: parent; leftMargin: 3; rightMargin: 3 }
                    text: modelData.n + " – " + (modelData.court || modelData.titre)
                    wrapMode: p.deuxLignes ? Text.Wrap : Text.NoWrap; maximumLineCount: p.deuxLignes ? 2 : 1; lineHeight: 0.92
                    elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    color: Theme.texte; font { family: Theme.corps; pixelSize: Math.min(12, 10 + p.largeurCarte / 60) }
                }
            }
        }
    }
    // Lien lumineux entre deux cartes associées
    Rectangle {
        id: lien
        property var a: p.surbrillance.length === 2 ? p.centreDe(p.surbrillance[0]) : null
        property var b: p.surbrillance.length === 2 ? p.centreDe(p.surbrillance[1]) : null
        visible: a !== null && b !== null
        z: 50; height: 3; radius: 2; color: Theme.champagne; opacity: 0.85
        width: visible ? Math.hypot(b.x - a.x, b.y - a.y) : 0
        x: visible ? (a.x + b.x) / 2 - width / 2 : 0; y: visible ? (a.y + b.y) / 2 : 0
        rotation: visible ? Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI : 0
    }
    function centreDe(numero) {
        for (var i = 0; i < poses.count; i++) { var o = poses.itemAt(i); if (o && o.numero === numero) return Qt.point(o.cx + o.width / 2, o.cy + o.height / 2) }
        return null
    }
    Repeater {
        id: poses
        model: cartes
        Item {
            id: q
            required property int index
            required property int numero
            required property string nom
            required property string image
            required property bool envers
            required property int position
            required property string nature
            required property string titre
            required property real px
            required property real py
            required property real departX
            required property real departY
            required property bool ouverte
            required property bool immediate
            readonly property bool ajoutee: nature === "complementaire" || nature === "recouvrement"
            readonly property int couche: { var k = 0; for (var i = 0; i < index; i++) if (cartes.get(i).position === position && cartes.get(i).nature === nature) k++; return k }
            readonly property bool eclairee: p.surbrillance.indexOf(numero) >= 0
            property real progres: immediate ? 1 : 0
            width: p.largeurCarte * (ajoutee ? 0.78 : 1); height: width * 1.6
            property real cx: p.coinX(px) + (nature === "complementaire" ? p.largeurCarte * 0.42 : nature === "recouvrement" ? p.largeurCarte * (0.11 + couche * 0.14) : 0)
            property real cy: p.coinY(py) + (nature === "complementaire" ? p.hauteurCarte * 0.3 : nature === "recouvrement" ? p.hauteurCarte * (0.06 + couche * 0.17) : 0)
            x: departX - width / 2 + (cx - departX + width / 2) * progres
            y: departY - height / 2 + (cy - departY + height / 2) * progres
            z: eclairee ? 40 : ajoutee ? 20 + index : zone.containsMouse ? 30 : index
            opacity: p.surbrillance.length && !eclairee ? 0.35 : 1
            Behavior on opacity { NumberAnimation { duration: Theme.duree(200) } }
            NumberAnimation on progres { running: !q.immediate; to: 1; duration: Theme.duree(560) + 1; easing.type: Easing.OutCubic }
            Carte {
                anchors.fill: parent
                image: q.image; nom: q.nom; envers: q.envers; retournee: q.ouverte
                lumineuse: q.eclairee || (p.selection > 0 && p.selection === q.position && !q.ajoutee) || carteFocus.activeFocus
                scale: zone.containsMouse ? 1.05 : 1
                Behavior on scale { NumberAnimation { duration: Theme.duree(140) } }
            }
            Item { id: carteFocus; anchors.fill: parent; activeFocusOnTab: q.ouverte
                Accessible.role: Accessible.Button
                Accessible.name: q.ouverte ? q.nom + ", " + q.titre + (q.envers ? ", à l'envers" : "") : "Carte face cachée"
                Keys.onReturnPressed: p.agrandir(q.numero) }
            MouseArea {
                id: zone
                anchors.fill: parent; hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: (m) => {
                    if (q.position > 0) p.selection = m.button === Qt.RightButton && p.selection === q.position ? 0 : q.position
                    if (m.button === Qt.LeftButton && q.ouverte) p.agrandir(q.numero)
                }
                ToolTip.visible: containsMouse && q.ouverte
                ToolTip.delay: 350
                ToolTip.text: q.nom + (q.envers ? " (à l'envers)" : "") + "\n" + q.titre
            }
        }
    }
}

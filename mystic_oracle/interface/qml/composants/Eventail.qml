import QtQuick

// Éventail des cartes restantes, face cachée. Le contenu des cartes n'est jamais transmis à l'interface.
Item {
    id: e
    property int nombre: 0
    property bool actif: true
    property real largeurCarte: 92
    readonly property real rayon: Math.max(width * 1.35, 900)
    readonly property real pas: 27 / rayon            // angle entre deux cartes, en radians
    property real decalage: (nombre - 1) / 2          // carte placée au centre
    property int survol: -1
    signal choisie(int rang, point origine)
    clip: true
    activeFocusOnTab: actif && nombre > 0
    Accessible.role: Accessible.List
    Accessible.name: "Éventail de " + nombre + " cartes face cachée. Flèches pour parcourir, Entrée pour choisir."

    function recentrer() { mouvement.enabled = false; decalage = (nombre - 1) / 2; mouvement.enabled = true }
    function borner(v) { return Math.max(0, Math.min(nombre - 1, v)) }
    function centre(i) {
        var a = (i - decalage) * pas
        return Qt.point(width / 2 + rayon * Math.sin(a), haut + largeurCarte * 0.8 + rayon * (1 - Math.cos(a)))
    }
    function choisir(i) { if (actif && i >= 0 && i < nombre) { var p = centre(i); survol = -1; choisie(i, p) } }
    readonly property real haut: 22
    Behavior on decalage { id: mouvement; NumberAnimation { duration: Theme.duree(260); easing.type: Easing.OutCubic } }
    onNombreChanged: decalage = borner(decalage)

    Keys.onLeftPressed: { survol = borner((survol < 0 ? Math.round(decalage) + 1 : survol) - 1); decalage = survol }
    Keys.onRightPressed: { survol = borner((survol < 0 ? Math.round(decalage) - 1 : survol) + 1); decalage = survol }
    Keys.onReturnPressed: choisir(survol)
    Keys.onEnterPressed: choisir(survol)
    Keys.onSpacePressed: choisir(survol)

    Repeater {
        model: e.nombre
        Image {
            id: k
            required property int index
            readonly property real a: (index - e.decalage) * e.pas
            readonly property bool leve: e.survol === index
            width: e.largeurCarte; height: width * 1.6
            source: donnees.jeuActif.dos
            sourceSize.width: 200
            mipmap: true
            visible: Math.abs(e.rayon * Math.sin(a)) < e.width / 2 + width
            opacity: !e.actif ? 0.5 : Math.min(1, Math.max(0, (e.width / 2 + 10 - Math.abs(e.rayon * Math.sin(a))) / 90))
            x: e.width / 2 + e.rayon * Math.sin(a) - width / 2
            y: e.haut + e.rayon * (1 - Math.cos(a)) - (leve ? 20 : 0)
            z: leve ? 1000 : index
            scale: leve ? 1.1 : 1
            rotation: a * 180 / Math.PI
            Behavior on y { NumberAnimation { duration: Theme.duree(150); easing.type: Easing.OutCubic } }
            Behavior on scale { NumberAnimation { duration: Theme.duree(150) } }
        }
    }
    MouseArea {
        id: souris
        anchors.fill: parent
        hoverEnabled: true
        property real departX: 0
        property real departD: 0
        property bool glisse: false
        cursorShape: e.actif && e.survol >= 0 ? Qt.PointingHandCursor : Qt.ArrowCursor
        // La carte visible sous le pointeur est la plus à droite dont le bord gauche l'a dépassé.
        function rang(mx, my) {
            var dy = e.rayon + e.haut + e.largeurCarte * 0.8 - my
            var a = Math.atan2(mx - e.width / 2, dy)
            var i = Math.floor(e.decalage + (a + e.largeurCarte / 2 / e.rayon) / e.pas)
            var c = e.borner(i), y = e.haut + e.rayon * (1 - Math.cos((c - e.decalage) * e.pas))
            if (i > e.nombre - 1 && a > (e.nombre - 1 - e.decalage) * e.pas + e.largeurCarte / 2 / e.rayon) return -1
            return i < 0 || my < y - 22 ? -1 : c
        }
        onPositionChanged: (m) => {
            if (pressed && Math.abs(m.x - departX) > 8) glisse = true
            if (glisse) { mouvement.enabled = false; e.decalage = e.borner(departD - (m.x - departX) / 27); mouvement.enabled = true; e.survol = -1 }
            else e.survol = e.actif ? rang(m.x, m.y) : -1
        }
        onExited: e.survol = -1
        onPressed: (m) => { departX = m.x; departD = e.decalage; glisse = false; e.forceActiveFocus() }
        onReleased: (m) => { if (!glisse) e.choisir(rang(m.x, m.y)); glisse = false }
        onWheel: (w) => { e.survol = -1; e.decalage = e.borner(e.decalage - (w.angleDelta.y || w.angleDelta.x) / 40) }
    }
}

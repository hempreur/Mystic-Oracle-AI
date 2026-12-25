import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

// Création d'une méthode : on ajoute des emplacements, puis on les déplace sur le plateau.
Popup {
    id: ed
    property string identifiant: ""
    property int actif: 0
    parent: Overlay.overlay; anchors.centerIn: parent
    modal: true; focus: true; padding: 22; closePolicy: Popup.CloseOnEscape
    width: Math.min(1080, parent ? parent.width - 60 : 1080); height: Math.min(720, parent ? parent.height - 60 : 720)
    background: Rectangle { radius: 18; color: "#FA130A38"; border.color: Theme.bordOr }
    Overlay.modal: Rectangle { color: "#99060318" }
    ListModel { id: places }
    function ouvrir(id) {
        places.clear(); identifiant = id || ""
        if (id) {
            var m = donnees.methode(id)
            nom.text = m.nom; description.text = m.description; regle.text = m.regle; domaine.choisir(m.domaine || "")
            for (var i = 0; i < m.positions.length; i++) { var p = m.positions[i]; places.append({ titre: p.titre, role: p.role, px: p.x, py: p.y }) }
            montrer(0)
        } else { nom.clear(); description.clear(); regle.clear(); domaine.choisir(""); ajouter() }
        open()
    }
    function montrer(i) { actif = i; titreP.text = places.get(i).titre; roleP.choisir(places.get(i).role) }
    function ajouter() {
        var n = places.count
        // Première case libre de la grille, pour ne jamais superposer deux emplacements.
        for (var k = 0; k < 28; k++) {
            var x = [0, 1, -1, 2, -2, 3, -3][k % 7], y = Math.floor(k / 7), libre = true
            for (var i = 0; i < n; i++) if (Math.abs(places.get(i).px - x) < 0.9 && Math.abs(places.get(i).py - y) < 0.9) libre = false
            if (libre) break
        }
        places.append({ titre: "Emplacement " + (n + 1), role: "situation", px: x, py: y })
        montrer(n)
    }
    function enregistrer() {
        var l = []
        for (var i = 0; i < places.count; i++) { var p = places.get(i); l.push({ titre: p.titre, role: p.role, x: p.px, y: p.py }) }
        if (donnees.enregistrerMethode({ id: identifiant, nom: nom.text, description: description.text, regle: regle.text, domaine: domaine.currentValue ?? "", positions: l })) close()
    }
    contentItem: ColumnLayout {
        spacing: 12
        Titre { text: ed.identifiant ? "Modifier la méthode" : "Nouvelle méthode de tirage"; font.pixelSize: 24 * Theme.echelle }
        RowLayout {
            Layout.fillWidth: true; spacing: 10
            Champ { id: nom; Layout.fillWidth: true; placeholderText: "Nom de la méthode"; maximumLength: 60 }
            Selecteur { id: domaine; implicitWidth: 240; model: [{ id: "", nom: "Domaine selon la question" }].concat(donnees.domaines) }
        }
        Champ { id: description; Layout.fillWidth: true; placeholderText: "Description courte" }
        Champ { id: regle; Layout.fillWidth: true; placeholderText: "Règle de lecture (facultative)" }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 14
            Rectangle {
                id: surface
                readonly property real pasX: width / 7.4
                readonly property real pasY: height / 4.3
                readonly property real lc: Math.min(pasX * 0.8, pasY * 0.58)
                Layout.fillWidth: true; Layout.fillHeight: true; radius: 14; color: "#66200F4E"; border.color: Theme.bord; clip: true
                Repeater {
                    model: places
                    Rectangle {
                        id: em
                        required property int index
                        required property string titre
                        required property real px
                        required property real py
                        width: surface.lc; height: width * 1.6; radius: 7
                        x: surface.width / 2 + px * surface.pasX - width / 2
                        y: surface.pasY * (py + 0.55) - height / 2
                        color: ed.actif === index ? "#CC6A2BD0" : "#CC2A1560"
                        border { width: ed.actif === index ? 2 : 1; color: Theme.or }
                        Column {
                            anchors.centerIn: parent; width: parent.width - 8
                            Titre { text: em.index + 1; anchors.horizontalCenter: parent.horizontalCenter }
                            Texte { width: parent.width; text: em.titre; font.pixelSize: 10; horizontalAlignment: Text.AlignHCenter; maximumLineCount: 3; elide: Text.ElideRight }
                        }
                        MouseArea {
                            property point prise
                            anchors.fill: parent; cursorShape: Qt.SizeAllCursor
                            onPressed: (m) => { ed.montrer(em.index); prise = Qt.point(m.x, m.y) }
                            // Aimantation au quart d'emplacement, pour des dispositions régulières.
                            onPositionChanged: (m) => {
                                var c = mapToItem(surface, m.x - prise.x + em.width / 2, m.y - prise.y + em.height / 2)
                                places.setProperty(em.index, "px", Math.max(-3, Math.min(3, Math.round((c.x - surface.width / 2) / surface.pasX * 4) / 4)))
                                places.setProperty(em.index, "py", Math.max(0, Math.min(3.25, Math.round((c.y / surface.pasY - 0.55) * 4) / 4)))
                            }
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.preferredWidth: 270; Layout.maximumWidth: 270; Layout.fillHeight: true; spacing: 10
                Bouton { Layout.fillWidth: true; compact: true; icone: "plus"; text: "Ajouter un emplacement"; enabled: places.count < 28; onClicked: ed.ajouter() }
                Texte { Layout.fillWidth: true; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: "Faites glisser les emplacements pour composer la disposition." }
                Titre { text: "Emplacement " + (ed.actif + 1) }
                Champ { id: titreP; Layout.fillWidth: true; placeholderText: "Titre"; maximumLength: 60; onTextEdited: places.setProperty(ed.actif, "titre", text) }
                Texte { text: "Rôle dans la lecture"; font.pixelSize: Theme.petit; color: Theme.texteDoux }
                Selecteur { id: roleP; Layout.fillWidth: true; model: donnees.roles; onActivated: places.setProperty(ed.actif, "role", currentValue) }
                Bouton { compact: true; danger: true; discret: true; icone: "trash-2"; text: "Retirer"; enabled: places.count > 1; onClicked: { var i = ed.actif; places.remove(i); ed.montrer(Math.max(0, i - 1)) } }
                Item { Layout.fillHeight: true }
            }
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight; spacing: 10
            Bouton { discret: true; text: "Annuler"; onClicked: ed.close() }
            Bouton { principal: true; icone: "save"; text: "Enregistrer la méthode"; enabled: nom.text.trim() !== ""; onClicked: ed.enregistrer() }
        }
    }
}

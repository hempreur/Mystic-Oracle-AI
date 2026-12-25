import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property int choisie: 0
    property var fiche: ({})
    property string domaine: "general"
    property bool edition: false
    property string categorie: ""
    readonly property var filtrees: {
        var r = simple(recherche.text)
        return donnees.cartes.filter(c => (!categorie || c.categorie === categorie) && (!r || String(c.numero) === r || isNaN(r) && simple(c.nom + " " + c.mots).indexOf(r) >= 0))
    }
    function simple(t) { return t.trim().toLowerCase().replace(/œ/g, "oe").normalize("NFD").replace(/[\u0300-\u036f]/g, "") }
    function ouvrir(n) { edition = false; choisie = n; fiche = donnees.carte(n) }
    Connections {
        target: donnees
        function onJeuxChange() { if (page.choisie) page.fiche = donnees.carte(page.choisie); if (!page.fiche.numero) page.choisie = 0 }
    }
    ColumnLayout {
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; right: volet.visible ? volet.left : parent.right; rightMargin: volet.visible ? 12 : 0 }
        spacing: 10
        RowLayout {
            Layout.fillWidth: true; spacing: 9
            Champ { id: recherche; Layout.fillWidth: true; placeholderText: "Nom, numéro ou mot-clé" }
            Selecteur { implicitWidth: 195; model: [{ id: "", nom: "Toutes les catégories" }].concat(donnees.categories); onActivated: page.categorie = currentValue }
            Selecteur {
                id: choixJeu
                implicitWidth: 185; model: donnees.jeux
                function caler() { choisir(donnees.jeuActif.id) }
                Component.onCompleted: caler()
                onModelChanged: Qt.callLater(caler)
                onActivated: donnees.choisirJeu(currentValue)
            }
            BoutonIcone { icone: "upload"; aide: "Importer un jeu de cartes (.zip)"; onClicked: importation.open() }
            BoutonIcone { icone: "download"; aide: "Exporter ce jeu"; onClicked: exportation.open() }
            BoutonIcone { icone: "trash-2"; aide: "Supprimer ce jeu importé"; visible: !donnees.jeuActif.integre; onClicked: suppression.open() }
        }
        GridView {
            id: grille
            Layout.fillWidth: true; Layout.fillHeight: true
            readonly property int colonnes: Math.max(3, Math.floor(width / 142))
            cellWidth: (width - 8) / colonnes; cellHeight: cellWidth * 1.6 + 4
            clip: true; model: page.filtrees; boundsBehavior: Flickable.StopAtBounds
            cacheBuffer: 600
            ScrollBar.vertical: Defilement {}
            delegate: Item {
                id: dc
                required property var modelData
                width: grille.cellWidth; height: grille.cellHeight
                activeFocusOnTab: true
                Keys.onReturnPressed: page.ouvrir(modelData.numero)
                Accessible.role: Accessible.Button; Accessible.name: modelData.numero + ", " + modelData.nom
                Carte {
                    anchors.centerIn: parent; width: parent.width - 14
                    image: dc.modelData.image; nom: dc.modelData.nom
                    lumineuse: page.choisie === dc.modelData.numero || dc.activeFocus
                    scale: zc.containsMouse ? 1.04 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.duree(140) } }
                }
                MouseArea { id: zc; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.ouvrir(dc.modelData.numero) }
            }
            Texte { anchors.centerIn: parent; visible: grille.count === 0; text: "Aucune carte ne correspond à cette recherche."; color: Theme.texteDoux }
        }
    }
    Panneau {
        id: volet
        visible: page.choisie > 0
        width: Math.min(470, page.width * 0.42)
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        Flickable {
            anchors.fill: parent; anchors.margins: 18
            contentHeight: fc.height; clip: true; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: Defilement {}
            Column {
                id: fc
                width: parent.width - 12; spacing: 13
                Row {
                    width: parent.width; spacing: 16
                    Image {
                        width: 150; height: 240; source: page.fiche.image ?? ""; mipmap: true; fillMode: Image.PreserveAspectFit
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: loupe.open() }
                    }
                    Column {
                        width: parent.width - 166; spacing: 8
                        Titre { width: parent.width; text: page.fiche.nom ?? ""; font.pixelSize: 25 * Theme.echelle }
                        Texte { width: parent.width; color: Theme.or; text: page.fiche.numero ? "N° " + page.fiche.numero + " · " + page.fiche.categorie : "" }
                        Texte { width: parent.width; color: Theme.champagne; text: page.fiche.mots ?? "" }
                        Texte { visible: page.fiche.personnalisee === true; width: parent.width; font.pixelSize: Theme.petit; color: Theme.violetClair; text: "Fiche personnalisée par vos soins" }
                        Row {
                            spacing: 6
                            Bouton { compact: true; icone: page.edition ? "check" : "pencil"; text: page.edition ? "Terminer" : "Modifier"; onClicked: { forceActiveFocus(); page.edition = !page.edition } }
                            BoutonIcone { icone: "rotate-ccw"; aide: "Rétablir la fiche d'origine"; visible: page.fiche.personnalisee === true; onClicked: donnees.retablirCarte(page.choisie) }
                            BoutonIcone { icone: "x"; aide: "Fermer la fiche"; onClicked: page.choisie = 0 }
                        }
                    }
                }
                Texte { visible: !page.edition; width: parent.width; font.italic: true; color: Theme.texteDoux; lineHeight: 1.2; text: page.fiche.symbolique ?? "" }
                Column {
                    visible: !page.edition; width: parent.width; spacing: 11
                    Titre { text: "Selon le domaine" }
                    Flow {
                        width: parent.width; spacing: 5
                        Repeater { model: donnees.domaines; Bouton { required property var modelData; compact: true; text: modelData.nom; principal: page.domaine === modelData.id; onClicked: page.domaine = modelData.id } }
                    }
                    Texte { width: parent.width; font.pixelSize: Theme.grand; lineHeight: 1.2; text: page.fiche.interpretations ? page.fiche.interpretations[page.domaine] : "" }
                    Repeater {
                        model: [["Côté favorable", page.fiche.positif, Theme.favorable], ["Côté difficile", page.fiche.defavorable, Theme.difficile], ["Lecture neutre", page.fiche.neutre, Theme.texteDoux], ["Conseil", page.fiche.conseil, Theme.champagne],
                                ["À l'envers (règle documentée)", page.fiche.envers, Theme.champagne], ["Repère de temps", page.fiche.temporel, Theme.champagne], ["Effet sur les cartes voisines", page.fiche.voisinage ? "Cette carte " + page.fiche.voisinage + "." : "", Theme.champagne]].filter(x => x[1])
                        Column {
                            required property var modelData
                            width: fc.width; spacing: 2
                            Texte { text: modelData[0]; color: modelData[2]; font.weight: Font.Bold; font.pixelSize: Theme.petit + 0.5 }
                            Texte { width: parent.width; text: modelData[1] }
                        }
                    }
                    Titre { visible: (page.fiche.associations ?? []).length > 0; text: "Associations"; topPadding: 6 }
                    Repeater {
                        model: page.fiche.associations ?? []
                        Row {
                            id: la
                            required property var modelData
                            width: fc.width; spacing: 11
                            Image { width: 38; height: 61; source: la.modelData.image; sourceSize.width: 114; mipmap: true; MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.ouvrir(la.modelData.numero) } }
                            Column {
                                width: parent.width - 49; spacing: 2
                                Texte { width: parent.width; font.weight: Font.Bold; text: la.modelData.nom; color: la.modelData.tonalite === "favorable" ? Theme.favorable : la.modelData.tonalite === "defavorable" ? Theme.difficile : Theme.champagne }
                                Texte { width: parent.width; text: la.modelData.texte + (la.modelData.documentee ? "" : " (association personnalisée)") }
                            }
                        }
                    }
                    Titre { text: "Mes notes"; topPadding: 6 }
                    ZoneTexte {
                        id: notes
                        width: parent.width; height: 100; placeholderText: "Vos observations sur cette carte"
                        property int pour: 0
                        // Le texte suit la fiche affichée, sans dépendre d'une liaison que la saisie romprait.
                        Connections { target: page; function onFicheChanged() { if (page.fiche.numero !== notes.pour || !notes.zone.activeFocus) { notes.pour = page.fiche.numero ?? 0; notes.text = page.fiche.note ?? "" } } }
                        onModifiee: if (pour) donnees.noterCarte(pour, text)
                    }
                    Texte { visible: !!page.fiche.note_documentaire; width: parent.width; font.pixelSize: Theme.petit; color: Theme.or; text: page.fiche.note_documentaire ?? "" }
                    Texte { visible: !!page.fiche.sources; width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: "Mots-clés recoupés auprès de :\n" + (page.fiche.sources ?? "") + "\nTextes d'interprétation : rédaction originale du projet." }
                }
                Column {
                    visible: page.edition; width: parent.width; spacing: 10
                    Texte { width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: "Vos textes remplacent ceux du logiciel dans les lectures. La fiche d'origine reste récupérable." }
                    Repeater {
                        // La liste n'est construite qu'à l'ouverture : enregistrer un champ ne perturbe pas la saisie du suivant.
                        id: champs
                        model: []
                        Column {
                            id: ed
                            required property var modelData
                            width: fc.width; spacing: 4
                            Texte { text: ed.modelData[1]; color: Theme.champagne; font.pixelSize: Theme.petit + 0.5 }
                            ZoneTexte {
                                property string dernier: ed.modelData[2]
                                width: parent.width; height: 74; text: ed.modelData[2]
                                onModifiee: if (text !== dernier) { dernier = text; donnees.modifierCarte(ed.modelData[3], ed.modelData[0], text) }
                            }
                        }
                    }
                }
            }
        }
    }
    onEditionChanged: {
        var f = fiche
        champs.model = !edition ? [] : [["mots_cles", "Mots-clés, séparés par des virgules", f.mots], ["symbolique", "Description symbolique", f.symbolique], ["significations.positif", "Côté favorable", f.positif],
            ["significations.defavorable", "Côté difficile", f.defavorable], ["significations.neutre", "Lecture neutre", f.neutre], ["conseil", "Conseil", f.conseil]]
            .concat(donnees.domaines.map(d => ["interpretations." + d.id, d.nom, f.interpretations[d.id]])).map(l => l.concat([f.numero]))
    }
    Popup {
        id: loupe
        parent: Overlay.overlay; anchors.centerIn: parent; modal: true; focus: true; padding: 0; background: null
        Overlay.modal: Rectangle { color: "#CC060318" }
        contentItem: Image {
            source: page.fiche.image ?? ""; mipmap: true; fillMode: Image.PreserveAspectFit
            height: loupe.parent ? loupe.parent.height - 70 : 700; width: height * 0.625
            MouseArea { anchors.fill: parent; onClicked: loupe.close() }
        }
    }
    FileDialog { id: importation; title: "Importer un jeu de cartes"; nameFilters: ["Jeu de cartes (*.zip)"]; onAccepted: donnees.importerJeu(selectedFile) }
    FileDialog { id: exportation; title: "Exporter le jeu"; fileMode: FileDialog.SaveFile; defaultSuffix: "zip"; nameFilters: ["Jeu de cartes (*.zip)"]; onAccepted: donnees.exporterJeu(selectedFile) }
    Dialogue { id: suppression; titre: "Supprimer ce jeu ?"; texte: "« " + donnees.jeuActif.nom + " » et ses illustrations seront effacés de cet ordinateur. Vos consultations restent enregistrées."; action: "Supprimer"; danger: true; onValide: donnees.supprimerJeu(donnees.jeuActif.id) }
}

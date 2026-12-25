import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtQuick.Layouts
import "../composants"

// Fiches des personnes : proches et clients.
Item {
    id: page
    property string filtre: "tous"
    property int choisie: 0
    property var fiche: ({})
    property var suivi: ({ consultations: [], retours: [], nombre: 0 })
    readonly property var liste: donnees.personnes.filter(p => (filtre === "tous" || p.type === filtre) && simple(p.nom).indexOf(simple(recherche.text)) >= 0)
    function simple(t) { return t.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }
    function choisir(id) { choisie = id; actualiser() }
    function actualiser() {
        fiche = choisie ? donnees.fiche(choisie) : {}
        if (!fiche.nom) { choisie = 0; fiche = {} }
        suivi = choisie ? donnees.suiviPersonne(choisie) : { consultations: [], retours: [], nombre: 0 }
    }
    function nomDe(liste, id) { var t = liste.find(x => x.id === id); return t && id ? t.nom : "" }
    Connections {
        target: donnees
        function onPersonnesChange() { page.actualiser() }
        function onHistoriqueChange() { page.actualiser() }
    }
    RowLayout {
        anchors.fill: parent; spacing: 12
        ColumnLayout {
            Layout.fillWidth: false; Layout.preferredWidth: page.width * 0.32; Layout.maximumWidth: 400; Layout.fillHeight: true; spacing: 10
            Bouton { objectName: "nouvelleFiche"; Layout.fillWidth: true; principal: true; icone: "plus"; text: "Nouvelle fiche"; onClicked: formulaire.creer(page.filtre === "proche" ? "proche" : "client", (id) => page.choisir(id)) }
            Champ { id: recherche; Layout.fillWidth: true; placeholderText: "Rechercher un nom" }
            Onglets { Layout.fillWidth: true; hauteur: 34; valeur: page.filtre; model: [{ id: "tous", nom: "Tous" }, { id: "client", nom: "Clients" }, { id: "proche", nom: "Proches" }]; onChoisi: (f) => page.filtre = f }
            ListView {
                id: vue
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 7; model: page.liste
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Defilement {}
                delegate: ItemDelegate {
                    id: l
                    required property var modelData
                    width: ListView.view.width - 10; height: 58
                    onClicked: page.choisir(modelData.id)
                    Accessible.name: modelData.nom
                    contentItem: RowLayout {
                        spacing: 12
                        Rectangle {
                            implicitWidth: 36; implicitHeight: 36; radius: 18; color: l.modelData.type === "client" ? "#AA7A5A12" : "#AA5B2FB8"; border.color: Theme.bordOr
                            Titre { anchors.centerIn: parent; text: l.modelData.nom.charAt(0).toUpperCase(); font.pixelSize: 17 }
                        }
                        Column {
                            Layout.fillWidth: true; spacing: 2
                            Texte { width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.DemiBold; text: l.modelData.nom }
                            Texte { width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: (l.modelData.type === "client" ? "Client" : "Proche") + " · " + l.modelData.age_texte }
                        }
                        Icone { visible: donnees.personne.id === l.modelData.id; nom: "circle-check"; taille: 18; Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
                    }
                    background: Rectangle { radius: 11; color: page.choisie === l.modelData.id ? "#AA5B2FB8" : l.hovered ? "#663F1F8E" : Theme.verreFonce; border.color: l.activeFocus ? Theme.champagne : Theme.bord }
                }
                Texte {
                    anchors.centerIn: parent; width: parent.width - 40; horizontalAlignment: Text.AlignHCenter; visible: vue.count === 0; color: Theme.texteDoux
                    text: donnees.personnes.length ? "Aucune fiche ne correspond." : "Créez une fiche pour chaque personne que vous recevez : ses tirages y seront réunis."
                }
            }
        }
        Panneau {
            Layout.fillWidth: true; Layout.fillHeight: true
            Texte { visible: !page.choisie; anchors.centerIn: parent; width: parent.width - 80; horizontalAlignment: Text.AlignHCenter; text: "Choisissez une fiche pour voir la personne et l'histoire de ses tirages."; color: Theme.texteDoux }
            ColumnLayout {
                visible: page.choisie > 0; anchors { fill: parent; margins: 20 } spacing: 13
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 3
                        Titre { Layout.fillWidth: true; font.pixelSize: 27 * Theme.echelle; text: page.fiche.nom ?? "" }
                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; text: page.choisie ? (page.fiche.type === "client" ? "Client" : "Proche") + " · " + page.fiche.age_texte + " · " + page.fiche.date + ", " + page.fiche.pays : "" }
                    }
                    BoutonIcone { icone: "pencil"; aide: "Modifier la fiche"; onClicked: formulaire.modifier(page.choisie) }
                    BoutonIcone { icone: "download"; aide: "Exporter toutes les données de cette personne"; onClicked: export_.open() }
                    BoutonIcone { icone: "trash-2"; aide: "Supprimer la fiche"; onClicked: { tout.checked = false; suppression.open() } }
                }
                Flickable {
                    Layout.fillWidth: true; Layout.fillHeight: true; contentHeight: col.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: Defilement {}
                    Column {
                        id: col
                        width: parent.width - 14; spacing: 12
                        Repeater {
                            model: [["Situation", page.nomDe(donnees.situations, page.fiche.situation)], ["Activité", page.fiche.activite], ["Vit actuellement", page.fiche.residence],
                                    ["Lecture", page.nomDe(donnees.accords, page.fiche.accord)], ["Téléphone", page.fiche.telephone], ["Courriel", page.fiche.courriel]].filter(x => x[1])
                            Row {
                                required property var modelData
                                width: col.width; spacing: 10
                                Texte { width: 130; color: Theme.or; text: parent.modelData[0] }
                                Texte { width: parent.width - 140; text: parent.modelData[1] }
                            }
                        }
                        Titre { visible: !!page.fiche.notes; text: "Notes privées" }
                        Texte { visible: !!page.fiche.notes; width: parent.width; textFormat: Text.PlainText; text: page.fiche.notes ?? "" }
                        Titre { visible: page.suivi.retours.length > 0; text: "Cartes qui reviennent"; topPadding: 6 }
                        Flow {
                            width: parent.width; spacing: 12; visible: page.suivi.retours.length > 0
                            Repeater {
                                model: page.suivi.retours
                                Column {
                                    id: ret
                                    required property var modelData
                                    width: 84; spacing: 5
                                    Carte { width: 84; image: ret.modelData.image; nom: ret.modelData.nom }
                                    Texte { width: 84; horizontalAlignment: Text.AlignHCenter; font.pixelSize: Theme.petit - 1; text: ret.modelData.nom + "\n" + ret.modelData.fois + " fois" }
                                }
                            }
                        }
                        Texte { visible: page.suivi.retours.length > 0; width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: visible ? "Sur " + page.suivi.nombre + " tirages. Le hasard seul ferait sortir chaque carte environ " + String(page.suivi.retours[0].hasard).replace(".", ",") + " fois." : "" }
                        Titre { text: "Ses tirages"; topPadding: 6 }
                        Texte { visible: page.suivi.consultations.length === 0; width: parent.width; color: Theme.texteDoux; text: "Aucun tirage enregistré pour cette personne." }
                        Repeater {
                            model: page.suivi.consultations
                            ItemDelegate {
                                id: t
                                required property var modelData
                                width: col.width; height: 56
                                onClicked: racine.voirConsultation(modelData.id)
                                contentItem: RowLayout {
                                    spacing: 10
                                    Column {
                                        Layout.fillWidth: true; spacing: 2
                                        Texte { width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.DemiBold; text: t.modelData.question || "Sans question précise" }
                                        Texte { width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: t.modelData.date + " · " + t.modelData.methode_nom + (t.modelData.suite_de ? " · suite d'un tirage" : "") }
                                    }
                                    Bouton { compact: true; icone: "rotate-ccw"; text: "Reprendre"; aide: "Reposer cette question et comparer les deux tirages"; onClicked: racine.reprendre(t.modelData.id) }
                                }
                                background: Rectangle { radius: 10; color: t.hovered ? "#885B2FB8" : "#80160C3E"; border.color: t.activeFocus ? Theme.champagne : Theme.bord }
                            }
                        }
                    }
                }
                Bouton { principal: true; icone: "cartes"; text: "Nouveau tirage pour " + (page.fiche.nom ?? ""); onClicked: { donnees.choisirPersonne(page.choisie); racine.nouveauTirage("") } }
            }
        }
    }
    Dialogue {
        id: suppression
        titre: "Supprimer la fiche de " + (page.fiche.nom ?? "") + " ?"; action: "Supprimer"; danger: true
        texte: "L'identité, les coordonnées, les notes et les cartes du jour seront effacées définitivement."
        onValide: { var id = page.choisie; page.choisie = 0; donnees.supprimerFiche(id, tout.checked) }
        Interrupteur { id: tout; text: "Effacer aussi ses " + page.suivi.nombre + " tirages"; visible: page.suivi.nombre > 0 }
        Texte { width: parent.width; visible: page.suivi.nombre > 0 && !tout.checked; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: "Les tirages conservés gardent le nom, la date et le pays de naissance." }
    }
    FileDialog { id: export_; title: "Exporter la fiche"; fileMode: FileDialog.SaveFile; defaultSuffix: "txt"; nameFilters: ["Texte (*.txt)"]; onAccepted: donnees.exporterFiche(page.choisie, selectedFile) }
}

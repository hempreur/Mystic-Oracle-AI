import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

// Identité de la personne qui consulte, demandée avant toute question.
Popup {
    id: f
    property int identifiant: 0
    property var suite: null            // ce que l'on voulait faire avant d'être interrompu
    property var controle: ({ valide: false, erreur: "", age: -1, resume: "" })
    readonly property var actuelle: donnees.personne
    parent: Overlay.overlay; anchors.centerIn: parent
    modal: true; focus: true; padding: 26
    width: 540
    background: Rectangle { radius: 18; color: "#F7150B3E"; border.color: Theme.bordOr }
    Overlay.modal: Rectangle { color: "#99060318" }

    function ouvrir(action) { suite = action ?? null; charger(actuelle.nom ? actuelle : null); open() }
    function charger(p) {
        identifiant = p && p.id > 0 ? p.id : 0
        nom.text = p ? p.nom : ""; date.text = p ? p.date : ""; pays.text = p ? p.pays : ""
        memoire.checked = !p || p.id > 0
        verifier(); nom.forceActiveFocus()
    }
    function verifier() { controle = donnees.verifierPersonne(nom.text, date.text, pays.text) }
    function valider() {
        verifier()
        if (!controle.valide) return
        if (donnees.enregistrerPersonne(identifiant, nom.text, date.text, pays.text, memoire.checked)) terminer()
    }
    function terminer() { var s = suite; suite = null; close(); if (s) s() }
    function simple(t) { return t.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }

    contentItem: Column {
        spacing: 13
        Titre { text: f.identifiant ? "Vos informations" : "Faisons connaissance"; font.pixelSize: 25 * Theme.echelle }
        Texte { width: parent.width; color: Theme.texteDoux; lineHeight: 1.15; text: "Ces informations personnalisent la lecture. Elles n'influencent jamais les cartes tirées et restent sur cet ordinateur." }
        Flow {
            width: parent.width; spacing: 6; visible: donnees.personnes.length > 0
            Repeater {
                model: donnees.personnes
                Bouton {
                    required property var modelData
                    compact: true; text: modelData.nom + ", " + modelData.age_texte; principal: f.identifiant === modelData.id
                    onClicked: f.charger(modelData)
                }
            }
            Bouton { compact: true; icone: "plus"; text: "Autre personne"; onClicked: f.charger(null) }
        }
        Texte { text: "Nom ou prénom"; font.weight: Font.DemiBold }
        Champ { id: nom; width: parent.width; maximumLength: 60; placeholderText: "Comment souhaitez-vous être appelé(e) ?"; onTextChanged: f.verifier(); onAccepted: date.forceActiveFocus() }
        Texte { text: "Date de naissance"; font.weight: Font.DemiBold }
        Row {
            width: parent.width; spacing: 14
            Champ {
                id: date
                property int avant: 0
                width: 190; maximumLength: 10; placeholderText: "JJ/MM/AA"
                inputMethodHints: Qt.ImhDate
                // Les barres obliques se placent toutes seules pendant la saisie.
                onTextEdited: {
                    if (length > avant && /^(\d{2}|\d{2}\/\d{2})$/.test(text)) text += "/"
                    avant = length
                }
                onTextChanged: { avant = length; f.verifier() }
                onAccepted: pays.forceActiveFocus()
            }
            Texte {
                anchors.verticalCenter: parent.verticalCenter; width: parent.width - 204
                font.weight: f.controle.age >= 0 ? Font.DemiBold : Font.Normal
                color: f.controle.age >= 0 ? Theme.champagne : date.length >= 8 ? Theme.difficile : Theme.texteDoux
                text: f.controle.age >= 0 ? f.controle.resume : date.length >= 8 ? f.controle.erreur_date : "L'âge se calcule automatiquement."
            }
        }
        Texte {
            visible: f.controle.age >= 0 && f.controle.age < 18; width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux
            text: f.controle.age < 10 ? "Si l'année n'est pas la bonne, écrivez-la en quatre chiffres, par exemple 01/01/1926." : "La lecture sera adaptée à une personne mineure."
        }
        Texte { text: "Pays de naissance"; font.weight: Font.DemiBold }
        Champ { id: pays; width: parent.width; maximumLength: 60; placeholderText: "Commencez à écrire, par exemple Fra"; onTextChanged: f.verifier(); onAccepted: f.valider() }
        Flow {
            readonly property string cherche: f.simple(pays.text)
            readonly property var trouves: cherche.length < 2 || donnees.pays.indexOf(pays.text) >= 0 ? [] : donnees.pays.filter(p => f.simple(p).split(/[ '(-]/).some(m => m.startsWith(cherche)) || f.simple(p).startsWith(cherche)).slice(0, 5)
            width: parent.width; spacing: 6; visible: trouves.length > 0
            Repeater { model: parent.trouves; Bouton { required property string modelData; compact: true; text: modelData; onClicked: { valide.forceActiveFocus(); pays.text = modelData } } }
        }
        Interrupteur { id: memoire; text: "Me reconnaître la prochaine fois"; checked: true }
        Texte { visible: !memoire.checked; width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: donnees.reglages.historique ? "Ce profil sera oublié à la fermeture. Il figurera toutefois dans les consultations enregistrées dans l'historique." : "Ce profil sera oublié à la fermeture." }
        Item {
            width: parent.width; height: 44
            Bouton { visible: f.identifiant > 0; danger: true; discret: true; compact: true; icone: "trash-2"; text: "Supprimer ce profil"; anchors.verticalCenter: parent.verticalCenter; onClicked: suppression.open() }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 10
                Bouton { discret: true; text: "Annuler"; onClicked: { f.suite = null; f.close() } }
                Bouton { id: valide; objectName: "continuer"; principal: true; text: "Continuer"; enabled: f.controle.valide; onClicked: f.valider() }
            }
        }
    }
    Dialogue {
        id: suppression
        titre: "Supprimer ce profil ?"; action: "Supprimer"; danger: true
        texte: "Le nom, la date et le pays de naissance seront effacés. Les consultations déjà enregistrées les conservent : supprimez-les depuis l'historique si vous le souhaitez."
        onValide: { donnees.supprimerPersonne(f.identifiant); f.charger(null) }
    }
}

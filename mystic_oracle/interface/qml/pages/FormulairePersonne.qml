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

    property string genre: "proche"
    property string mode: "consulter"   // consulter : la personne devient active ; fiche : création ou modification
    property bool details: false
    function ouvrir(action) { mode = "consulter"; suite = action ?? null; genre = "proche"; charger(actuelle.nom ? donnees.fiche(actuelle.id) : null); open() }
    // Depuis les fiches : « action » reçoit l'identifiant créé.
    function creer(type, action) { mode = "fiche"; suite = action ?? null; genre = type; charger(null); details = type === "client"; open() }
    function modifier(id) { mode = "fiche"; suite = null; charger(donnees.fiche(id)); details = true; open() }
    function charger(p) {
        identifiant = p && p.id > 0 ? p.id : 0
        nom.text = p ? p.nom : ""; date.text = p ? p.date : ""; pays.text = p ? p.pays : ""
        if (p) genre = p.type
        memoire.checked = !p || p.id > 0
        accord.choisir(p ? p.accord : ""); situation.choisir(p ? p.situation : "")
        activite.text = p ? p.activite : ""; residence.text = p ? p.residence : ""
        telephone.text = p ? p.telephone : ""; courriel.text = p ? p.courriel : ""; notes.text = p ? p.notes : ""
        details = !!p && [p.accord, p.situation, p.activite, p.residence, p.telephone, p.courriel, p.notes].some(x => !!x)
        verifier(); nom.forceActiveFocus()
    }
    function verifier() { controle = donnees.verifierPersonne(nom.text, date.text, pays.text) }
    function valider() {
        verifier()
        if (!controle.valide) return
        var avant = donnees.personnes.map(p => p.id)
        var champs = { nom: nom.text, date: date.text, pays: pays.text, type: genre, accord: accord.currentValue, situation: situation.currentValue,
                       activite: activite.text, residence: residence.text, telephone: telephone.text, courriel: courriel.text, notes: notes.text }
        if (!donnees.enregistrerFiche(identifiant, champs, mode === "fiche" || memoire.checked, mode === "consulter")) return
        var cree = donnees.personnes.find(p => avant.indexOf(p.id) < 0)
        terminer(cree ? cree.id : identifiant)
    }
    function terminer(id) { var s = suite; suite = null; close(); if (s) s(id) }
    function simple(t) { return t.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }

    contentItem: Column {
        spacing: 13
        Titre { text: f.mode === "fiche" ? (f.identifiant ? "Modifier la fiche" : "Nouvelle fiche") : f.identifiant ? "Vos informations" : "Faisons connaissance"; font.pixelSize: 25 * Theme.echelle }
        Texte { width: parent.width; color: Theme.texteDoux; lineHeight: 1.15; text: "Ces informations personnalisent la lecture. Elles n'influencent jamais les cartes tirées et restent sur cet ordinateur." }
        Flow {
            width: parent.width; spacing: 6; visible: f.mode === "consulter" && donnees.personnes.length > 0
            Repeater {
                model: donnees.personnes.slice(0, 8)
                Bouton {
                    required property var modelData
                    compact: true; text: modelData.nom + ", " + modelData.age_texte; principal: f.identifiant === modelData.id
                    onClicked: f.charger(donnees.fiche(modelData.id))
                }
            }
            Bouton { compact: true; icone: "plus"; text: "Autre personne"; onClicked: f.charger(null) }
        }
        Onglets { visible: f.mode === "fiche"; width: parent.width; hauteur: 34; valeur: f.genre; model: [{ id: "client", nom: "Client" }, { id: "proche", nom: "Proche" }]; onChoisi: (g) => f.genre = g }
        Texte { text: "Nom ou prénom"; font.weight: Font.DemiBold }
        Champ { id: nom; width: parent.width; maximumLength: 60; placeholderText: f.mode === "fiche" ? "Nom de la personne" : "Comment souhaitez-vous être appelé(e) ?"; onTextChanged: f.verifier(); onAccepted: date.forceActiveFocus() }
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
        Bouton { compact: true; discret: true; icone: f.details ? "minus" : "plus"; text: "Précisions facultatives"; aide: "Elles rendent la lecture plus juste"; onClicked: f.details = !f.details }
        Grid {
            visible: f.details; width: parent.width; columns: 2; spacing: 10
            readonly property real moitie: (width - 10) / 2
            Selecteur { id: accord; width: parent.moitie; model: donnees.accords.map(x => ({ id: x.id, nom: x.id ? x.nom : "Accord : non précisé" })) }
            Selecteur { id: situation; width: parent.moitie; enabled: f.controle.age < 0 || f.controle.age >= 18; model: donnees.situations.map(x => ({ id: x.id, nom: x.id ? x.nom : "Situation : non précisée" })) }
            Champ { id: activite; width: parent.moitie; maximumLength: 60; placeholderText: "Activité ou métier" }
            Champ { id: residence; width: parent.moitie; maximumLength: 60; placeholderText: "Pays où l'on vit" }
            Champ { id: telephone; visible: f.mode === "fiche"; width: parent.moitie; maximumLength: 40; placeholderText: "Téléphone" }
            Champ { id: courriel; visible: f.mode === "fiche"; width: parent.moitie; maximumLength: 120; placeholderText: "Courriel" }
        }
        ZoneTexte { id: notes; visible: f.details && f.mode === "fiche"; width: parent.width; height: 74; placeholderText: "Notes privées, jamais transmises à l'IA" }
        Interrupteur { id: memoire; visible: f.mode === "consulter"; text: "Me reconnaître la prochaine fois"; checked: true }
        Texte { visible: f.mode === "consulter" && !memoire.checked; width: parent.width; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: donnees.reglages.historique ? "Ce profil sera oublié à la fermeture. Il figurera toutefois dans les consultations enregistrées dans l'historique." : "Ce profil sera oublié à la fermeture." }
        Item {
            width: parent.width; height: 44
            Bouton { visible: f.identifiant > 0 && f.mode === "consulter"; danger: true; discret: true; compact: true; icone: "trash-2"; text: "Supprimer ce profil"; anchors.verticalCenter: parent.verticalCenter; onClicked: suppression.open() }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 10
                Bouton { discret: true; text: "Annuler"; onClicked: { f.suite = null; f.close() } }
                Bouton { id: valide; objectName: "continuer"; principal: true; text: f.mode === "fiche" ? "Enregistrer" : "Continuer"; enabled: f.controle.valide; onClicked: f.valider() }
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

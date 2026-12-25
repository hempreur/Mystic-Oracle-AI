import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property var recentes: donnees.consultations("", false).slice(0, 4)
    Connections { target: donnees; function onHistoriqueChange() { page.recentes = donnees.consultations("", false).slice(0, 4) } }
    Panneau {
        anchors.fill: parent; opacite: 0.35; clip: true
        Image { anchors.fill: parent; anchors.margins: 1; source: ressources + "/images/plateau.png"; fillMode: Image.PreserveAspectCrop; opacity: 0.85 }
        Flickable {
            anchors.fill: parent; anchors.margins: 28
            contentHeight: col.height; clip: true; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: Defilement {}
            ColumnLayout {
                id: col
                width: Math.min(parent.width - 14, 1080); x: (parent.width - width) / 2
                spacing: 22
                Titre { Layout.topMargin: 14; Layout.fillWidth: true; text: "Que souhaitez-vous éclairer ?"; font.pixelSize: 38 * Theme.echelle }
                Texte {
                    Layout.maximumWidth: 640; Layout.fillWidth: true; font.pixelSize: Theme.grand; color: Theme.texteDoux; lineHeight: 1.25
                    text: "Posez votre question, tirez vos cartes et lisez ce qu'elles suggèrent ensemble. Tout reste sur cet ordinateur."
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    PastillePersonne { Layout.preferredWidth: 210; implicitHeight: 50; personne: donnees.personne; onClicked: formulaire.ouvrir() }
                    Champ {
                        id: q
                        readOnly: !donnees.personne.nom
                        onActiveFocusChanged: if (activeFocus && readOnly) formulaire.ouvrir(() => q.forceActiveFocus())
                        Layout.fillWidth: true; implicitHeight: 50; font.pixelSize: Theme.grand; maximumLength: 1000; placeholderText: readOnly ? "Présentez-vous d'abord, puis posez votre question" : "Votre question"; onAccepted: go.clicked() }
                    Bouton {
                        id: go
                        implicitHeight: 50; principal: true; icone: "cartes"; text: "Commencer"
                        onClicked: racine.avecPersonne(() => { consultation.poserQuestion(q.text); racine.nouveauTirage(q.text, q.text.trim() ? consultation.contexte.recommandations[0].id : ""); q.clear() })
                    }
                }
                GridLayout {
                    Layout.fillWidth: true; columns: page.width > 820 ? 3 : 2; columnSpacing: 14; rowSpacing: 14
                    Repeater {
                        model: [["carte_du_jour", "Carte du jour", "Un thème pour la journée", "star"], ["croix", "Tirage en croix", "Une vue d'ensemble en cinq cartes", "compass"], ["amour", "Amour et sentiments", "Faire le point sur votre cœur", "heart"],
                                ["travail", "Travail et carrière", "Situer votre parcours", "briefcase"], ["oui_non", "Oui, non ou incertain", "Trois cartes, une tendance", "circle-check"], ["generale", "Consultation générale", "Les grands domaines de votre vie", "eye"]]
                        Button {
                            id: tuile
                            required property var modelData
                            Layout.fillWidth: true; Layout.preferredWidth: 10; implicitHeight: 84
                            hoverEnabled: true
                            Accessible.name: modelData[1]
                            onClicked: if (modelData[0] === "carte_du_jour") racine.pageActive = "jour"; else racine.nouveauTirage(q.text, modelData[0])
                            contentItem: RowLayout {
                                spacing: 14
                                Icone { nom: tuile.modelData[3]; taille: 28; Layout.leftMargin: 10; Layout.preferredWidth: 28; Layout.preferredHeight: 28 }
                                ColumnLayout {
                                    spacing: 3
                                    Titre { Layout.fillWidth: true; text: tuile.modelData[1] }
                                    Texte { Layout.fillWidth: true; text: tuile.modelData[2]; color: Theme.texteDoux; font.pixelSize: Theme.petit + 0.5 }
                                }
                            }
                            background: Panneau { dore: tuile.hovered || tuile.activeFocus; color: tuile.hovered ? "#B02C1668" : Theme.verreFonce }
                        }
                    }
                }
                Panneau {
                    visible: !ia.estPrete && !ia.etat.verification && donnees.reglages.utiliser_ia
                    Layout.fillWidth: true; Layout.preferredHeight: li.height + 30; dore: true
                    RowLayout {
                        id: li
                        x: 18; y: 15; width: parent.width - 36; spacing: 16
                        Icone { nom: "cpu"; taille: 28; Layout.preferredWidth: 28; Layout.preferredHeight: 28 }
                        Texte { Layout.fillWidth: true; text: ia.etat.disponible ? "Ollama est actif, mais aucun modèle n'est installé. Choisissez-en un pour obtenir des lectures rédigées par l'IA." : "L'IA locale n'est pas encore active. En attendant, les lectures viennent des règles symboliques du logiciel." }
                        Bouton { compact: true; text: "Configurer l'IA"; onClicked: racine.aller("parametres", "ia") }
                    }
                }
                ColumnLayout {
                    visible: page.recentes.length > 0
                    Layout.fillWidth: true; spacing: 8
                    Titre { text: "Dernières consultations"; font.pixelSize: 20 * Theme.echelle }
                    Repeater {
                        model: page.recentes
                        ItemDelegate {
                            id: rec
                            required property var modelData
                            Layout.fillWidth: true; implicitHeight: 50
                            onClicked: racine.rouvrir(modelData.id)
                            contentItem: RowLayout {
                                spacing: 14
                                Texte { Layout.fillWidth: true; Layout.leftMargin: 8; elide: Text.ElideRight; wrapMode: Text.NoWrap; text: (rec.modelData.personne ? rec.modelData.personne + " · " : "") + (rec.modelData.question || "Sans question précise") }
                                Texte { text: rec.modelData.methode_nom; color: Theme.or; font.pixelSize: Theme.petit; wrapMode: Text.NoWrap }
                                Texte { text: rec.modelData.date; color: Theme.texteDoux; font.pixelSize: Theme.petit; wrapMode: Text.NoWrap; Layout.rightMargin: 8 }
                            }
                            background: Rectangle { radius: 10; color: rec.hovered ? "#885B2FB8" : "#80160C3E"; border.color: rec.activeFocus ? Theme.champagne : Theme.bord }
                        }
                    }
                }
                Texte { Layout.fillWidth: true; Layout.bottomMargin: 10; font.pixelSize: Theme.petit; color: Theme.texteDoux; text: donnees.avertissement }
            }
        }
    }
}

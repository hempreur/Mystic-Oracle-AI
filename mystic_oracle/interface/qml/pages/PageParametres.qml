import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property string rubrique: "apparence"
    readonly property var r: donnees.reglages
    onRubriqueChanged: def.contentY = 0
    RowLayout {
        anchors.fill: parent; spacing: 12
        Panneau {
            Layout.preferredWidth: 220; Layout.fillHeight: true
            Column {
                anchors.fill: parent; anchors.margins: 8; spacing: 4
                Repeater {
                    model: [["apparence", "Apparence", "eye"], ["sons", "Sons et décor", "sparkles"], ["lecture", "Tirage et lecture", "cartes"], ["ia", "IA locale", "cpu"], ["methodes", "Mes méthodes", "layers"], ["donnees", "Données et vie privée", "save"], ["apropos", "À propos et sources", "info"]]
                    ItemDelegate {
                        id: it
                        required property var modelData
                        width: parent.width; height: 42; onClicked: page.rubrique = modelData[0]
                        Accessible.name: modelData[1]
                        contentItem: Row {
                            spacing: 11
                            Icone { nom: it.modelData[2]; taille: 18; anchors.verticalCenter: parent.verticalCenter }
                            Texte { text: it.modelData[1]; anchors.verticalCenter: parent.verticalCenter }
                        }
                        background: Rectangle { radius: 9; color: page.rubrique === it.modelData[0] ? "#AA6A2BD0" : it.hovered ? "#447A3FE0" : "transparent"; border.width: it.activeFocus ? 2 : 0; border.color: Theme.champagne }
                    }
                }
            }
        }
        Panneau {
            Layout.fillWidth: true; Layout.fillHeight: true
            Flickable {
                id: def
                anchors.fill: parent; anchors.margins: 24; contentHeight: contenu.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Defilement {}
                ColumnLayout {
                    id: contenu
                    width: Math.min(def.width - 14, 820)
                    // ------------------------------------------------ apparence
                    ColumnLayout {
                        visible: page.rubrique === "apparence"; Layout.fillWidth: true; spacing: 22
                        Titre { text: "Apparence"; font.pixelSize: 24 * Theme.echelle }
                        Ligne {
                            nom: "Transparence de la fenêtre"; aide: "Laisse deviner votre bureau derrière l'application."
                            Reglette { from: 0; to: 0.45; value: 1 - page.r.transparence; onMoved: donnees.regler("transparence", 1 - value) }
                            Texte { text: Math.round((1 - page.r.transparence) * 100) + " %" }
                        }
                        Ligne {
                            nom: "Taille du texte"
                            Reglette { from: 0.9; to: 1.35; stepSize: 0.05; snapMode: Slider.SnapAlways; value: page.r.taille_texte; onMoved: donnees.regler("taille_texte", value) }
                            Texte { text: Math.round(page.r.taille_texte * 100) + " %" }
                        }
                        Interrupteur { text: "Animations des cartes et de l'interface"; checked: page.r.animations; onToggled: donnees.regler("animations", checked) }
                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; text: "F11 active ou quitte le plein écran. Ctrl+N ouvre un nouveau tirage." }
                    }
                    // ------------------------------------------------ sons et décor
                    ColumnLayout {
                        visible: page.rubrique === "sons"; Layout.fillWidth: true; spacing: 22
                        Titre { text: "Sons et décor"; font.pixelSize: 24 * Theme.echelle }
                        Texte { visible: !ambiance.sortieAudio; Layout.fillWidth: true; color: Theme.champagne; text: "Aucune sortie audio détectée. Branchez un casque ou des haut-parleurs, puis relancez l'application." }
                        Interrupteur { text: "Bruits de cartes"; enabled: ambiance.sortieAudio; checked: page.r.effets_sonores; onToggled: { donnees.regler("effets_sonores", checked); ambiance.jouer("retourne") } }
                        Ligne {
                            nom: "Ambiance sonore"; aide: "Elle se tait quand la fenêtre est réduite. Tous les sons sont créés pour l'application."
                            Selecteur { implicitWidth: 330; enabled: ambiance.sortieAudio; model: ambiance.ambiances; Component.onCompleted: choisir(page.r.ambiance); onActivated: donnees.regler("ambiance", currentValue) }
                        }
                        Ligne {
                            nom: "Volume"
                            Reglette { enabled: ambiance.sortieAudio; from: 0; to: 1; value: page.r.volume; onMoved: donnees.regler("volume", value) }
                            Texte { text: Math.round(page.r.volume * 100) + " %" }
                        }
                        Ligne {
                            nom: "Décor"; aide: "Une teinte légère et quelques particules. Elles s'immobilisent si vous désactivez les animations."
                            Selecteur { implicitWidth: 330; model: ambiance.decors; Component.onCompleted: choisir(page.r.decor); onActivated: donnees.regler("decor", currentValue) }
                        }
                    }
                    // ------------------------------------------------ tirage
                    ColumnLayout {
                        visible: page.rubrique === "lecture"; Layout.fillWidth: true; spacing: 22
                        Titre { text: "Tirage et lecture"; font.pixelSize: 24 * Theme.echelle }
                        Ligne { nom: "Niveau d'interprétation"; Onglets { Layout.preferredWidth: 460; model: donnees.niveaux; valeur: page.r.niveau; onChoisi: (n) => donnees.regler("niveau", n) } }
                        Ligne { nom: "Style de lecture"; aide: "S'applique aux lectures rédigées par l'IA locale. Les cartes et leur sens ne changent pas."; Onglets { Layout.preferredWidth: 560; model: donnees.styles; valeur: page.r.style; onChoisi: (n) => donnees.regler("style", n) } }
                        Ligne {
                            nom: "Cartes à l'envers"; aide: "Huit lames ont une règle d'orientation documentée. Le réglage s'applique au prochain tirage."
                            Selecteur { implicitWidth: 430; model: donnees.orientations; Component.onCompleted: choisir(page.r.orientation); onActivated: donnees.regler("orientation", currentValue) }
                        }
                        Ligne {
                            nom: "Jeu de cartes"
                            Selecteur { id: sj; implicitWidth: 430; model: donnees.jeux; function caler() { choisir(donnees.jeuActif.id) } Component.onCompleted: caler(); onModelChanged: Qt.callLater(caler); onActivated: donnees.choisirJeu(currentValue) }
                        }
                    }
                    // ------------------------------------------------ IA
                    ColumnLayout {
                        visible: page.rubrique === "ia"; Layout.fillWidth: true; spacing: 18
                        Titre { text: "Intelligence artificielle locale"; font.pixelSize: 24 * Theme.echelle }
                        Interrupteur { text: "Utiliser l'IA pour rédiger les lectures"; checked: page.r.utiliser_ia; onToggled: { donnees.regler("utiliser_ia", checked); ia.actualiser() } }
                        Panneau {
                            Layout.fillWidth: true; implicitHeight: et.height + 30; dore: !ia.etat.disponible
                            RowLayout {
                                id: et
                                x: 16; y: 15; width: parent.width - 32; spacing: 14
                                Rectangle { implicitWidth: 12; implicitHeight: 12; radius: 6; color: ia.etat.disponible ? Theme.favorable : ia.etat.verification ? Theme.champagne : Theme.difficile }
                                Texte {
                                    Layout.fillWidth: true
                                    text: ia.etat.verification ? "Recherche d'Ollama en cours." : ia.etat.disponible ? "Ollama " + ia.etat.version + " est actif sur cet ordinateur." : ia.etat.installe ? "Ollama est installé, mais arrêté."
                                        : "Ollama n'est pas installé. C'est un logiciel gratuit (licence MIT) qui exécute l'IA sur votre ordinateur, sans envoyer vos questions en ligne."
                                }
                                Bouton { compact: true; visible: !ia.etat.disponible && !ia.etat.installe; icone: "external-link"; text: "Télécharger Ollama"; onClicked: ia.ouvrirPageOllama() }
                                Bouton { compact: true; visible: !ia.etat.disponible && ia.etat.installe; enabled: !ia.etat.verification; text: "Démarrer"; onClicked: ia.demarrer() }
                                BoutonIcone { icone: "rotate-ccw"; aide: "Vérifier à nouveau"; onClicked: ia.actualiser() }
                            }
                        }
                        Ligne {
                            nom: "Votre matériel"
                            Texte {
                                Layout.fillWidth: true; color: Theme.texteDoux
                                text: String(ia.infosMateriel.ram_go).replace(".", ",") + " Go de mémoire, " + ia.infosMateriel.coeurs + " cœurs logiques. " + (ia.infosMateriel.gpus.length ? ia.infosMateriel.gpus.map(g => g.nom + (g.vram_go ? " (" + String(g.vram_go).replace(".", ",") + " Go)" : "")).join(", ") : "Aucune carte graphique dédiée détectée : le mode processeur sera utilisé.")
                            }
                        }
                        Ligne {
                            nom: "Mode de calcul"; aide: "En automatique, Ollama répartit le modèle entre la carte graphique et le processeur."
                            Onglets { Layout.preferredWidth: 460; valeur: page.r.materiel; model: [{ id: "auto", nom: "Automatique" }, { id: "gpu", nom: "Carte graphique" }, { id: "cpu", nom: "Processeur" }]; onChoisi: (m) => donnees.regler("materiel", m) }
                        }
                        Ligne {
                            visible: ia.etat.modeles.length > 0; nom: "Modèle utilisé"
                            Selecteur {
                                id: sm
                                implicitWidth: 330; valueRole: "nom"; model: ia.etat.modeles
                                function caler() { choisir(page.r.modele) }
                                Component.onCompleted: caler()
                                onModelChanged: Qt.callLater(caler)
                                onActivated: donnees.regler("modele", currentValue)
                                Connections { target: donnees; function onReglagesChange() { sm.caler() } }
                            }
                            Bouton { compact: true; text: "Libérer la mémoire"; onClicked: ia.libererMemoire() }
                        }
                        Ligne {
                            nom: "Garder le modèle en mémoire"; aide: "Plus longtemps : réponses plus rapides. Moins longtemps : mémoire rendue plus vite."
                            Selecteur { model: [{ id: "0", nom: "Libérer après chaque réponse" }, { id: "5m", nom: "5 minutes" }, { id: "30m", nom: "30 minutes" }]; implicitWidth: 330; Component.onCompleted: choisir(page.r.conserver_modele); onActivated: donnees.regler("conserver_modele", currentValue) }
                        }
                        Titre { text: "Modèles proposés"; topPadding: 6 }
                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; font.pixelSize: Theme.petit; text: "Le téléchargement est la seule étape qui demande internet. Les tailles sont celles annoncées par Ollama ; les besoins en mémoire sont des estimations." }
                        Panneau {
                            visible: !!ia.telechargement.nom; Layout.fillWidth: true; implicitHeight: 78; dore: true
                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 14; spacing: 9
                                RowLayout {
                                    Texte { Layout.fillWidth: true; text: ia.telechargement.nom ? ia.telechargement.nom + " · " + ia.telechargement.etat + (ia.telechargement.total_go ? " : " + ia.telechargement.fait_go.toFixed(2).replace(".", ",") + " / " + ia.telechargement.total_go.toFixed(2).replace(".", ",") + " Go" : "") : "" }
                                    Bouton { compact: true; text: "Interrompre"; onClicked: ia.annulerTelechargement() }
                                }
                                Rectangle { Layout.fillWidth: true; implicitHeight: 8; radius: 4; color: "#99150C3C"; Rectangle { height: 8; radius: 4; color: Theme.or; width: parent.width * (ia.telechargement.part ?? 0) } }
                            }
                        }
                        Repeater {
                            model: ia.modelesProposes
                            Panneau {
                                id: mo
                                required property var modelData
                                Layout.fillWidth: true; implicitHeight: lm.height + 24; dore: modelData.conseille
                                RowLayout {
                                    id: lm
                                    x: 16; y: 12; width: parent.width - 32; spacing: 14
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 3
                                        Texte { Layout.fillWidth: true; font.weight: Font.Bold; text: mo.modelData.titre + " · " + mo.modelData.niveau + (mo.modelData.conseille ? " · conseillé pour votre ordinateur" : "") }
                                        Texte { Layout.fillWidth: true; color: Theme.champagne; font.pixelSize: Theme.petit; text: mo.modelData.taille_go.toFixed(1).replace(".", ",") + " Go à télécharger · " + mo.modelData.ram_go + " Go de RAM ou " + mo.modelData.vram_go + " Go de VRAM · " + mo.modelData.licence }
                                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; font.pixelSize: Theme.petit; text: mo.modelData.note }
                                    }
                                    Bouton { compact: true; visible: !mo.modelData.installe; icone: "download"; text: "Télécharger"; aide: ia.etat.disponible ? "" : "Installez et démarrez d'abord Ollama"; enabled: ia.etat.disponible && !ia.telechargement.nom; onClicked: { dl.modele = mo.modelData; dl.open() } }
                                    Bouton { compact: true; visible: mo.modelData.installe; text: page.r.modele === mo.modelData.nom ? "Utilisé" : "Utiliser"; enabled: page.r.modele !== mo.modelData.nom; onClicked: donnees.regler("modele", mo.modelData.nom) }
                                    BoutonIcone { visible: mo.modelData.installe; icone: "trash-2"; aide: "Supprimer ce modèle du disque"; onClicked: { sup.nomModele = mo.modelData.nom; sup.open() } }
                                }
                            }
                        }
                    }
                    // ------------------------------------------------ méthodes
                    ColumnLayout {
                        visible: page.rubrique === "methodes"; Layout.fillWidth: true; spacing: 12
                        Titre { text: "Mes méthodes de tirage"; font.pixelSize: 24 * Theme.echelle }
                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; text: "Composez votre propre disposition : nombre de cartes, place et rôle de chaque emplacement." }
                        Bouton { principal: true; icone: "plus"; text: "Créer une méthode"; onClicked: editeur.ouvrir("") }
                        Repeater {
                            model: donnees.methodes.filter(m => m.categorie === "personnel")
                            Panneau {
                                id: mp
                                required property var modelData
                                Layout.fillWidth: true; implicitHeight: 62
                                RowLayout {
                                    anchors.fill: parent; anchors.margins: 14
                                    Texte { Layout.fillWidth: true; font.weight: Font.DemiBold; text: mp.modelData.nom + " · " + mp.modelData.nombre + (mp.modelData.nombre > 1 ? " cartes" : " carte") }
                                    BoutonIcone { icone: "pencil"; aide: "Modifier"; onClicked: editeur.ouvrir(mp.modelData.id) }
                                    BoutonIcone { icone: "trash-2"; aide: "Supprimer"; onClicked: { supM.m = mp.modelData; supM.open() } }
                                }
                            }
                        }
                    }
                    // ------------------------------------------------ données
                    ColumnLayout {
                        visible: page.rubrique === "donnees"; Layout.fillWidth: true; spacing: 20
                        Titre { text: "Données et vie privée"; font.pixelSize: 24 * Theme.echelle }
                        Texte { Layout.fillWidth: true; text: "Vos questions, lectures et notes restent sur cet ordinateur. L'application n'envoie aucune statistique et ne contacte que l'IA installée localement. Seule exception, à votre demande : la recherche de mise à jour, qui n'envoie aucune donnée personnelle." }
                        Interrupteur { text: "Enregistrer mes consultations dans l'historique"; checked: page.r.historique; onToggled: donnees.regler("historique", checked) }
                        Ligne {
                            nom: "Personnes qui consultent"; aide: donnees.personnes.length ? donnees.personnes.map(p => p.nom).join(", ") : "Aucun profil enregistré."
                            Bouton { icone: "users"; text: "Gérer les fiches"; onClicked: racine.aller("clients") }
                        }
                        Texte { Layout.fillWidth: true; font.pixelSize: Theme.petit; color: Theme.champagne; text: "Si vous recevez des clients, vous êtes responsable de leurs données : demandez leur accord, ne notez que l'utile, et remettez ou effacez leur fiche s'ils le souhaitent. Les coordonnées et les notes privées ne sont jamais transmises à l'IA." }
                        Ligne {
                            nom: "Sauvegarde complète"; aide: "Profils, consultations, journal, notes, méthodes, jeux importés et réglages dans un seul fichier. Ce fichier n'est pas chiffré : conservez-le en lieu sûr."
                            Bouton { icone: "save"; text: "Sauvegarder"; onClicked: fs.open() }
                            Bouton { icone: "folder-open"; text: "Restaurer"; onClicked: fr.open() }
                        }
                        Ligne { nom: "Emplacement des données"; TextEdit { Layout.fillWidth: true; readOnly: true; selectByMouse: true; wrapMode: TextEdit.WrapAnywhere; color: Theme.texteDoux; font { family: Theme.corps; pixelSize: Theme.petit } text: donnees.dossierDonnees } }
                        Bouton { danger: true; icone: "trash-2"; text: "Supprimer toutes les consultations"; onClicked: tout.open() }
                    }
                    // ------------------------------------------------ à propos
                    ColumnLayout {
                        visible: page.rubrique === "apropos"; Layout.fillWidth: true; spacing: 14
                        Titre { text: "Mystic Oracle AI " + donnees.version; font.pixelSize: 24 * Theme.echelle }
                        Texte { Layout.fillWidth: true; lineHeight: 1.2; text: "Logiciel indépendant, inspiré de la structure de l'Oracle Gé créé par Gérard Barbier (éditions Trajectoire). Il n'est ni affilié à l'auteur ou à l'éditeur, ni approuvé par eux. Les illustrations et les textes d'interprétation sont originaux." }
                        Texte { Layout.fillWidth: true; color: Theme.champagne; text: donnees.avertissement }
                        Panneau {
                            Layout.fillWidth: true; implicitHeight: maj.height + 28; dore: donnees.miseAJour.nouvelle
                            RowLayout {
                                id: maj
                                x: 16; y: 14; width: parent.width - 32; spacing: 12
                                Texte { Layout.fillWidth: true; text: donnees.miseAJour.texte || "L'application ne cherche jamais de mise à jour toute seule." }
                                Bouton { compact: true; visible: donnees.miseAJour.nouvelle; principal: true; icone: "external-link"; text: "Ouvrir la page"; onClicked: donnees.ouvrirPageVersion() }
                                Bouton { compact: true; visible: !donnees.miseAJour.nouvelle; enabled: donnees.miseAJour.etat !== "recherche"; icone: "rotate-ccw"; text: "Rechercher une mise à jour"; onClicked: donnees.chercherMiseAJour() }
                            }
                        }
                        Titre { text: "Sources documentaires"; topPadding: 8 }
                        Repeater {
                            model: donnees.sources
                            Texte { required property var modelData; Layout.fillWidth: true; textFormat: Text.StyledText; text: "<b>" + modelData.id + " · " + modelData.titre + "</b> (" + modelData.editeur + ")<br>" + modelData.usage + (modelData.url ? "<br><font color='#CFC4EA'>" + modelData.url + "</font>" : "") }
                        }
                        Titre { text: "Composants libres"; topPadding: 8 }
                        Texte { Layout.fillWidth: true; color: Theme.texteDoux; text: "Qt et PySide6 (LGPL v3), Python (PSF), Ollama (MIT, installé séparément), pictogrammes Lucide (ISC), polices Marcellus, Cormorant Garamond et Mulish (SIL OFL 1.1)." }
                    }
                }
            }
        }
    }
    EditeurMethode { id: editeur }
    Dialogue {
        id: dl
        property var modele: ({})
        titre: "Télécharger " + (modele.titre ?? "") + " ?"; action: "Télécharger"
        texte: String(modele.taille_go ?? 0).replace(".", ",") + " Go seront téléchargés par Ollama depuis ollama.com, puis utilisés hors connexion.\n\nLicence : " + (modele.licence ?? "") + "\nMémoire conseillée : " + (modele.ram_go ?? "") + " Go de RAM ou " + (modele.vram_go ?? "") + " Go de VRAM."
        onValide: ia.telecharger(modele.nom)
    }
    Dialogue { id: sup; property string nomModele; titre: "Supprimer " + nomModele + " ?"; texte: "Ce modèle sera retiré d'Ollama, y compris pour vos autres logiciels. Il faudra le télécharger à nouveau pour s'en servir."; action: "Supprimer"; danger: true; onValide: ia.supprimerModele(nomModele) }
    Dialogue { id: supM; property var m: ({}); titre: "Supprimer « " + (m.nom ?? "") + " » ?"; texte: "Les consultations déjà faites avec cette méthode restent lisibles."; action: "Supprimer"; danger: true; onValide: donnees.supprimerMethode(m.id) }
    Dialogue { id: tout; titre: "Tout supprimer ?"; texte: "Toutes vos consultations seront effacées définitivement, sans récupération possible. Votre journal est conservé."; action: "Tout supprimer"; danger: true; onValide: donnees.toutSupprimer() }
    Dialogue { id: rest; property url fichier; titre: "Restaurer cette sauvegarde ?"; texte: "Vos données actuelles seront remplacées par celles de la sauvegarde."; action: "Restaurer"; danger: true; onValide: donnees.restaurer(fichier) }
    FileDialog { id: fs; title: "Sauvegarder mes données"; fileMode: FileDialog.SaveFile; defaultSuffix: "zip"; nameFilters: ["Sauvegarde (*.zip)"]; onAccepted: donnees.sauvegarder(selectedFile) }
    FileDialog { id: fr; title: "Restaurer une sauvegarde"; nameFilters: ["Sauvegarde (*.zip)"]; onAccepted: { rest.fichier = selectedFile; rest.open() } }
}

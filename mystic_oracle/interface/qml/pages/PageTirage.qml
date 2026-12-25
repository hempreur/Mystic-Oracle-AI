import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property string onglet: "lecture"
    property bool listeOuverte: true
    property bool auto: false
    readonly property var tirage: consultation.tirage
    readonly property var methode: consultation.methode
    readonly property bool physique: consultation.mode === "physique"
    readonly property bool occupe: consultation.etat !== "repos"
    readonly property bool pretALire: tirage.complet && plateau.toutesVisibles

    function commencer(question, methode) {
        if (question !== undefined) { champQuestion.text = question; champQuestion.cursorPosition = 0; consultation.poserQuestion(question) }
        if (methode) consultation.choisirMethode(methode)
        consultation.nouveau()
        onglet = "lecture"; listeOuverte = !methode
    }
    function synchroniser(ouvertes) {
        plateau.synchroniser(tirage.cartes, page.physique || ouvertes === true)
        if (tirage.choisies > 0) listeOuverte = false
    }
    function ajouter(nature, numero, envers) {
        plateau.prochainDepart = Qt.point(plateau.width / 2, plateau.height + 40)
        // Sans carte sélectionnée, le complément précise la dernière carte du tirage.
        consultation.ajouterCarte(plateau.selection || tirage.attendues, nature, numero, envers)
    }
    Connections {
        target: consultation
        function onRemise() { page.auto = false; plateau.vider(); eventail.recentrer(); panneau.suivre = true; panneau.contentY = 0 }
        // Une consultation rouverte affiche directement ses cartes ; un tirage neuf les pose face cachée.
        function onTirageChange() { page.synchroniser(plateau.nombre === 0 && consultation.aUneLecture) }
        function onContexteChange() { if (champQuestion.text.trim() !== consultation.question) champQuestion.text = consultation.question }
    }
    Component.onCompleted: { champQuestion.text = consultation.question; synchroniser(false) }
    Timer {
        interval: Theme.duree(210) + 5; repeat: true; running: page.auto && !paquet.enCours
        onTriggered: {
            plateau.prochainDepart = plateau.mapFromItem(eventail, eventail.width / 2, 90)
            if (!consultation.choisirAuHasard() || page.tirage.complet) page.auto = false
        }
    }

    // ------------------------------------------------------------------ zone centrale
    Panneau {
        id: centre
        anchors { left: parent.left; top: parent.top; bottom: barre.top; right: droite.left; rightMargin: 12; bottomMargin: 10 }
        opacite: 0.35
        clip: true
        Image {
            anchors.fill: parent; anchors.margins: 1
            source: ressources + "/images/plateau.png"
            fillMode: Image.PreserveAspectCrop; opacity: 0.85
        }
        ColumnLayout {
            id: entete
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
            spacing: 9
            RowLayout {
                spacing: 9
                PastillePersonne { Layout.preferredWidth: centre.width < 620 ? 130 : 190; personne: consultation.personne; onClicked: formulaire.ouvrir() }
                Champ {
                    id: champQuestion
                    readOnly: !consultation.personne.nom
                    onActiveFocusChanged: if (activeFocus && readOnly) formulaire.ouvrir(() => champQuestion.forceActiveFocus()); else if (!activeFocus) cursorPosition = 0  // montre le début de la question
                    Layout.fillWidth: true
                    implicitHeight: 42
                    leftPadding: 42; rightPadding: 40
                    font.pixelSize: Theme.grand
                    maximumLength: 1000
                    placeholderText: readOnly ? "Présentez-vous d'abord, puis posez votre question" : "Votre question, par exemple : comment va évoluer ma vie professionnelle ?"
                    onTextChanged: attente.restart()
                    onEditingFinished: consultation.poserQuestion(text)
                    Timer { id: attente; interval: 350; onTriggered: consultation.poserQuestion(champQuestion.text) }
                    Icone { nom: "message-circle"; x: 13; anchors.verticalCenter: parent.verticalCenter }
                    BoutonIcone {
                        icone: "x"; claire: true; aide: "Effacer la question"; visible: champQuestion.text !== ""
                        anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter }
                        onClicked: { champQuestion.clear(); champQuestion.forceActiveFocus() }
                    }
                }
            }
            RowLayout {
                spacing: 10
                Panneau {
                    Layout.fillWidth: true; Layout.preferredWidth: 10; Layout.preferredHeight: 58
                    Icone { id: ic; nom: "cartes"; taille: 28; x: 14; anchors.verticalCenter: parent.verticalCenter }
                    Column {
                        anchors { left: ic.right; leftMargin: 12; right: fl.left; verticalCenter: parent.verticalCenter }
                        spacing: 2
                        Texte { text: "Type de tirage"; font.pixelSize: Theme.petit; color: Theme.texteDoux }
                        Texte {
                            width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.DemiBold
                            text: page.methode.nom.replace(/ \(\d+ cartes\)/, "") + (page.methode.nombre ? " – " + page.methode.nombre + (page.methode.nombre > 1 ? " cartes" : " carte") : "")
                        }
                    }
                    Icone { id: fl; nom: "chevron-down"; taille: 18; rotation: page.listeOuverte ? 180 : 0; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } }
                    MouseArea {
                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.listeOuverte = !page.listeOuverte
                        Accessible.role: Accessible.Button; Accessible.name: "Afficher les types de tirage"
                    }
                }
                Panneau {
                    id: reco
                    readonly property var pistes: consultation.contexte.recommandations
                    readonly property bool adaptee: pistes.some(r => r.id === page.methode.id)
                    Layout.fillWidth: true; Layout.preferredWidth: 10; Layout.preferredHeight: 58
                    Icone { id: et; nom: "sparkles"; taille: 24; x: 13; anchors.verticalCenter: parent.verticalCenter }
                    Column {
                        anchors { left: et.right; leftMargin: 11; right: marque.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                        spacing: 2
                        Texte {
                            width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit; color: Theme.champagne
                            text: "Recommandation" + (consultation.contexte.domaine ? " · " + consultation.contexte.domaine : "")
                        }
                        Texte {
                            width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.DemiBold
                            text: reco.adaptee ? "Méthode adaptée à votre question" : reco.pistes[0].nom
                        }
                    }
                    Icone { id: marque; nom: reco.adaptee ? "circle-check" : "arrow-right"; taille: 21; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } }
                    MouseArea {
                        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: if (!reco.adaptee && !page.tirage.choisies) consultation.choisirMethode(reco.pistes[0].id)
                        ToolTip.visible: containsMouse; ToolTip.delay: 300
                        ToolTip.text: reco.pistes.map(r => r.nom + " : " + r.raison).join("\n")
                    }
                }
            }
            // Seconde personne d'un tirage à deux
            RowLayout {
                visible: page.methode.deux !== ""
                spacing: 10
                Icone { nom: "users"; taille: 20; Layout.preferredWidth: 20; Layout.preferredHeight: 20 }
                Selecteur {
                    id: duo
                    Layout.fillWidth: true; Layout.maximumWidth: 270; Layout.preferredWidth: 270; Layout.minimumWidth: 120
                    enabled: !page.occupe
                    model: [{ id: 0, nom: page.methode.deux === "requis" ? "Choisir la seconde personne" : "Sans seconde personne" }].concat(donnees.personnes.filter(p => p.id !== consultation.personne.id).map(p => ({ id: p.id, nom: p.nom + ", " + p.age_texte })))
                    function caler() { choisir(consultation.partenaire.id ?? 0) }
                    Component.onCompleted: caler()
                    onModelChanged: Qt.callLater(caler)
                    onActivated: consultation.choisirPartenaire(currentValue)
                    Connections { target: consultation; function onContexteChange() { duo.caler() } }
                }
                Bouton { compact: true; icone: "plus"; text: centre.width < 620 ? "" : "Nouvelle fiche"; aide: centre.width < 620 ? "Nouvelle fiche" : ""; enabled: !page.occupe; onClicked: formulaire.creer("proche", (id) => consultation.choisirPartenaire(id)) }
                Texte { visible: centre.width >= 620; Layout.fillWidth: true; font.pixelSize: Theme.petit; color: page.methode.erreur ? Theme.difficile : Theme.champagne; text: page.methode.erreur || (consultation.partenaire.nom ? "Assurez-vous d'avoir son accord pour utiliser ses informations." : "") }
            }
            // Suite d'une consultation précédente
            RowLayout {
                visible: !!consultation.suite.id
                spacing: 8
                Icone { nom: "history"; taille: 17; Layout.preferredWidth: 17; Layout.preferredHeight: 17 }
                Texte { Layout.fillWidth: true; font.pixelSize: Theme.petit; color: Theme.champagne; maximumLineCount: 2; elide: Text.ElideRight; text: consultation.suite.id ? "Suite du tirage du " + consultation.suite.date + " : " + consultation.suite.cartes : "" }
            }
            // Paramètre des méthodes à nombre variable
            RowLayout {
                visible: page.methode.variable !== "" && page.methode.deux === ""
                spacing: 10
                Champ {
                    id: parametre
                    Layout.preferredWidth: 270
                    placeholderText: page.methode.invite
                    text: page.methode.parametre
                    onAccepted: consultation.definirParametre(text)
                }
                Bouton { compact: true; text: "Appliquer"; onClicked: consultation.definirParametre(parametre.text) }
                Texte { Layout.fillWidth: true; font.pixelSize: Theme.petit; color: page.methode.erreur ? Theme.difficile : Theme.champagne; text: page.methode.erreur || page.methode.calcul }
            }
        }
        Plateau {
            id: plateau
            anchors { left: liste.visible ? liste.right : parent.left; right: parent.right; top: entete.bottom; bottom: bas.top; margins: 12; bottomMargin: 6 }
            positions: page.methode.positions
            visible: !paquet.enCours
            opacity: page.tirage.pret ? 1 : 0.18
            onAgrandir: (n) => zoom.ouvrir(n)
        }
        Texte {
            visible: !page.tirage.pret
            anchors.centerIn: plateau; width: 320
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Theme.grand; color: Theme.champagne
            text: page.methode.erreur || "Complétez le champ ci-dessus pour connaître le nombre de cartes."
        }
        PaquetAnime { id: paquet; anchors.fill: plateau; onFini: eventail.recentrer() }

        // Liste des méthodes
        Panneau {
            id: liste
            visible: page.listeOuverte
            width: 262
            anchors { left: parent.left; top: entete.bottom; bottom: parent.bottom; margins: 14; topMargin: 12 }
            color: "#D9150B3C"
            ListView {
                id: vueMethodes
                anchors.fill: parent; anchors.margins: 6
                clip: true
                model: donnees.methodes
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Defilement {}
                delegate: Column {
                    id: dm
                    required property var modelData
                    required property int index
                    readonly property bool actif: modelData.id === page.methode.id
                    readonly property bool premier: index === 0 || donnees.methodes[index - 1].groupe !== modelData.groupe
                    width: ListView.view.width - 8
                    Titre { visible: dm.premier; text: dm.modelData.groupe; font.pixelSize: 14.5 * Theme.echelle; topPadding: 9; bottomPadding: 4; leftPadding: 8 }
                    ItemDelegate {
                        id: bm
                        width: parent.width; height: 32
                        hoverEnabled: true
                        onClicked: { consultation.choisirMethode(dm.modelData.id); if (centre.width < 620) page.listeOuverte = false }
                        ToolTip.visible: hovered; ToolTip.delay: 500; ToolTip.text: dm.modelData.statut + "\n" + dm.modelData.description
                        contentItem: RowLayout {
                            spacing: 8
                            Rectangle { implicitWidth: 7; implicitHeight: 7; radius: 4; color: dm.modelData.documentee ? Theme.or : Theme.violetClair }
                            Texte { Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: Theme.normal - 0.5; font.weight: dm.actif ? Font.Bold : Font.Normal; text: dm.modelData.nom.replace(/ \(\d+ cartes\)/, "") }
                            Texte { text: dm.modelData.nombre || "n"; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit; color: Theme.texteDoux }
                        }
                        background: Rectangle { radius: 8; color: dm.actif ? "#AA6A2BD0" : bm.hovered ? "#447A3FE0" : "transparent"; border.width: dm.actif || bm.activeFocus ? 1 : 0; border.color: "#C9A0FF" }
                    }
                }
                footer: Column {
                    topPadding: 10; leftPadding: 8; spacing: 3
                    Repeater {
                        model: [["Méthode documentée", Theme.or], ["Méthode personnalisée", Theme.violetClair]]
                        Row {
                            id: leg
                            required property var modelData
                            spacing: 7
                            Rectangle { width: 7; height: 7; radius: 4; color: leg.modelData[1]; anchors.verticalCenter: parent.verticalCenter }
                            Texte { text: leg.modelData[0]; font.pixelSize: Theme.petit; color: Theme.texteDoux }
                        }
                    }
                }
            }
        }

        // Éventail, ou saisie d'un jeu physique
        Item {
            id: bas
            anchors { left: liste.visible ? liste.right : parent.left; right: parent.right; bottom: parent.bottom }
            height: page.tirage.complet || !page.tirage.pret ? 0 : page.physique ? 84 : Math.min(170, centre.height * 0.24)
            Eventail {
                id: eventail
                anchors.fill: parent
                visible: !page.physique && !page.tirage.complet && page.tirage.pret && !paquet.enCours
                nombre: page.tirage.restantes
                actif: !page.auto
                largeurCarte: Math.min(98, height * 0.62)
                onChoisie: (rang, origine) => { plateau.prochainDepart = plateau.mapFromItem(eventail, origine.x, origine.y); consultation.choisir(rang) }
            }
            Panneau {
                visible: page.physique && !page.tirage.complet && page.tirage.pret
                anchors { fill: parent; margins: 14 }
                RowLayout {
                    anchors { fill: parent; margins: 9 }
                    spacing: 10
                    Selecteur {
                        id: saisie
                        Layout.fillWidth: true; Layout.minimumWidth: 120
                        readonly property var prises: page.tirage.cartes.map(c => c.numero)
                        model: donnees.cartes.filter(c => prises.indexOf(c.numero) < 0).map(c => ({ id: c.numero, nom: c.numero + ". " + c.nom }))
                    }
                    Interrupteur { id: renversee; text: "À l'envers" }
                    Bouton { compact: true; icone: "plus"; text: "Poser"; onClicked: { consultation.saisir(saisie.currentValue, renversee.checked); renversee.checked = false } }
                    BoutonIcone { icone: "undo-2"; aide: "Retirer la dernière carte saisie"; enabled: page.tirage.choisies > 0; onClicked: consultation.annulerSaisie() }
                }
            }
        }
        // Compteur
        Rectangle {
            visible: page.tirage.pret && !page.tirage.complet && !paquet.enCours
            anchors { right: parent.right; bottom: bas.top; margins: 12 }
            width: cpt.implicitWidth + 24; height: 28; radius: 14
            color: Theme.verreFonce; border.color: Theme.bordOr
            Texte { id: cpt; anchors.centerIn: parent; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit + 0.5; text: page.tirage.choisies + " / " + page.tirage.attendues + (page.tirage.attendues > 1 ? " choisies" : " choisie") }
        }
    }

    // ------------------------------------------------------------------ barre d'actions
    RowLayout {
        id: barre
        anchors { left: parent.left; right: centre.right; bottom: parent.bottom }
        height: 48; spacing: 9
        readonly property bool serree: width < 680  // petites fenêtres : pictogrammes seuls, avec infobulle
        Onglets {
            Layout.preferredWidth: barre.serree ? 160 : 214; hauteur: 40
            valeur: consultation.mode
            model: [{ id: "main", nom: "À l'écran" }, { id: "physique", nom: "Jeu réel" }]
            onChoisi: (m) => consultation.definirMode(m)
        }
        Item { Layout.fillWidth: true }
        Bouton {
            readonly property string nom: page.tirage.choisies ? "Nouveau tirage" : "Mélanger"
            icone: "shuffle"; text: barre.serree ? "" : nom; aide: barre.serree ? nom : ""
            enabled: page.tirage.choisies > 0 || page.tirage.pret && !page.physique
            onClicked: { consultation.melanger(); if (!page.physique) paquet.melanger() }
        }
        Bouton { icone: "scissors"; text: barre.serree ? "" : "Couper"; aide: barre.serree ? "Couper" : ""; visible: !page.physique && !page.tirage.choisies; enabled: page.tirage.pret; onClicked: if (consultation.couper()) paquet.couper() }
        Bouton { icone: "zap"; text: "Automatique"; aide: "Tirer au hasard les cartes manquantes"; visible: !page.physique && !page.tirage.complet; enabled: page.tirage.pret && !page.auto; onClicked: page.auto = true }
        Bouton { icone: "eye"; text: "Retourner"; principal: true; visible: page.tirage.complet && !plateau.toutesVisibles; onClicked: plateau.retourner() }
        Bouton {
            visible: page.tirage.complet && plateau.toutesVisibles || page.occupe
            principal: true
            icone: page.occupe ? "circle-stop" : "sparkles"
            text: page.occupe ? "Arrêter" : consultation.perimee ? "Actualiser" : "Interpréter"
            aide: page.occupe ? "" : "Lire le tirage en fonction de votre question"
            enabled: page.occupe || page.pretALire
            onClicked: {
                if (page.occupe) { consultation.arreter(); return }
                panneau.suivre = true; panneau.contentY = 0; page.onglet = "lecture"
                consultation.interpreter()
            }
        }
    }

    // ------------------------------------------------------------------ panneau droit
    Panneau {
        id: droite
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        width: Math.max(380, Math.min(540, page.width * 0.385))
        opacite: 1.1
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 10
            spacing: 9
            Onglets {
                Layout.fillWidth: true
                valeur: page.onglet
                model: [{ id: "lecture", nom: "Interprétation" }, { id: "details", nom: "Détails du tirage" }, { id: "discussion", nom: "Discussion" }]
                onChoisi: (o) => { page.onglet = o; plateau.surbrillance = [] }
            }
            // ---- Interprétation
            ColumnLayout {
                visible: page.onglet === "lecture"
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: 8
                RowLayout {
                    Layout.fillWidth: true
                    Texte { text: "Niveau"; color: Theme.texteDoux; font.pixelSize: Theme.petit }
                    Onglets { Layout.fillWidth: true; hauteur: 30; valeur: donnees.reglages.niveau; model: donnees.niveaux; onChoisi: (n) => donnees.regler("niveau", n) }
                }
                RowLayout {
                    visible: ia.estPrete; Layout.fillWidth: true
                    Texte { text: "Style"; color: Theme.texteDoux; font.pixelSize: Theme.petit }
                    Onglets { Layout.fillWidth: true; hauteur: 30; valeur: donnees.reglages.style; model: donnees.styles; onChoisi: (n) => donnees.regler("style", n) }
                }
                Texte { visible: consultation.perimee; Layout.fillWidth: true; color: Theme.champagne; font.pixelSize: Theme.petit; text: "Le tirage ou le profil a changé depuis cette lecture. Actualisez-la pour en tenir compte." }
                Repeater { model: consultation.alertes; Texte { required property string modelData; Layout.fillWidth: true; text: modelData; color: Theme.difficile; font.pixelSize: Theme.petit } }
                Item {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    PanneauLecture { id: panneau; anchors.fill: parent; onAgrandir: (n) => zoom.ouvrir(n) }
                    Column {
                        visible: panneau.contentHeight < 40
                        anchors.centerIn: parent; width: parent.width - 60; spacing: 14
                        Icone {
                            id: attenteIcone
                            nom: page.occupe ? "sparkles" : "cartes"; taille: 46; anchors.horizontalCenter: parent.horizontalCenter
                            SequentialAnimation on opacity {
                                running: page.occupe && Theme.animations; loops: Animation.Infinite; alwaysRunToEnd: true
                                NumberAnimation { to: 0.35; duration: 800 }
                                NumberAnimation { to: 1; duration: 800 }
                            }
                        }
                        Texte {
                            width: parent.width; horizontalAlignment: Text.AlignHCenter; color: Theme.texteDoux
                            text: page.occupe ? "L'IA locale lit votre tirage. Le premier chargement du modèle peut prendre une minute."
                                : !page.tirage.pret ? page.methode.description
                                : !page.tirage.complet ? (page.physique ? "Saisissez les cartes tirées avec votre jeu, dans l'ordre des emplacements." : "Choisissez vos cartes dans l'éventail, en pensant à votre question.")
                                : !plateau.toutesVisibles ? "Vos cartes sont posées. Retournez-les pour découvrir le tirage."
                                : "Tout est prêt. Lancez l'interprétation quand vous le souhaitez."
                        }
                        Texte { visible: !page.tirage.complet; width: parent.width; horizontalAlignment: Text.AlignHCenter; font.pixelSize: Theme.petit; color: Theme.champagne; text: page.methode.regle }
                    }
                }
                Texte { visible: consultation.moteur !== ""; Layout.fillWidth: true; font.pixelSize: Theme.petit - 1; color: Theme.texteDoux; text: consultation.moteur + ". " + donnees.avertissement }
            }
            // ---- Détails
            Flickable {
                visible: page.onglet === "details"
                Layout.fillWidth: true; Layout.fillHeight: true
                contentHeight: det.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Defilement {}
                Column {
                    id: det
                    readonly property var d: consultation.details
                    width: parent.width - 12; spacing: 9
                    Titre { width: parent.width; text: page.methode.nom }
                    Texte { width: parent.width; text: page.methode.regle; color: Theme.texteDoux }
                    Texte {
                        width: parent.width; font.pixelSize: Theme.petit; color: page.methode.documentee ? Theme.or : Theme.violetClair
                        text: page.methode.statut + (page.methode.sources.length ? ". Sources : " + page.methode.sources.map(s => s.editeur).join(", ") : "")
                    }
                    Texte { visible: !page.pretALire; width: parent.width; topPadding: 20; text: "Les associations et la dynamique apparaîtront une fois les cartes retournées."; color: Theme.texteDoux }
                    Column {
                        visible: page.pretALire
                        width: parent.width; spacing: 9
                        Titre { text: "Dynamique"; topPadding: 6 }
                        Row {
                            width: parent.width; height: 26; spacing: 3
                            Repeater {
                                model: det.d.tons ? [["favorable", det.d.tons.favorable, "#4F9A72"], ["neutre", det.d.tons.neutre, "#6A5AA0"], ["difficile", det.d.tons.defavorable, "#A5563F"]].filter(x => x[1] > 0) : []
                                Rectangle {
                                    required property var modelData
                                    height: 26; radius: 6; color: modelData[2]
                                    width: (det.width - 6) * modelData[1] / Math.max(1, det.d.tons.favorable + det.d.tons.neutre + det.d.tons.defavorable)
                                    Texte { anchors.centerIn: parent; width: parent.width - 4; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.pixelSize: Theme.petit; text: modelData[1] + " " + modelData[0] + (modelData[1] > 1 ? "s" : "") }
                                }
                            }
                        }
                        Texte { visible: !!(det.d.oui_non && det.d.oui_non.reponse); width: parent.width; font.weight: Font.Bold; color: Theme.champagne; text: visible ? det.d.oui_non.reponse + " : " + det.d.oui_non.detail + "." : "" }
                        Texte { visible: !!(det.d.dominants && det.d.dominants.length); width: parent.width; text: visible ? "Thèmes récurrents : " + det.d.dominants.join(", ") : "" }
                        Repeater { model: det.d.temporalite ?? []; Texte { required property string modelData; width: det.width; text: modelData; color: Theme.champagne } }
                        Titre { visible: !!(det.d.suivi && det.d.suivi.phrase); text: "Depuis votre dernier tirage"; topPadding: 6 }
                        Texte { visible: !!(det.d.suivi && det.d.suivi.phrase); width: parent.width; text: visible ? det.d.suivi.phrase + " " + (det.d.suivi.communes.length ? "Reviennent : " + det.d.suivi.communes.map(c => c.nom).join(", ") + "." : "Aucune carte ne revient.") : "" }
                        Repeater { model: det.d.retours ?? []; Texte { required property var modelData; width: det.width; text: "• " + modelData.nom + " : sortie " + modelData.fois + " fois en " + modelData.tirages + " tirages (hasard : environ " + String(modelData.hasard).replace(".", ",") + ")." } }
                        Titre { visible: !!consultation.personne.nom; text: "Votre profil"; topPadding: 6 }
                        Texte { visible: !!consultation.personne.nom; width: parent.width; text: visible ? consultation.personne.age_texte + ", " + consultation.personne.etape_nom + ". Signe " + consultation.personne.signe + ", chemin de vie " + consultation.personne.chemin_de_vie + ", année personnelle " + consultation.personne.annee + "." : "" }
                        Repeater { model: det.d.resonances ?? []; Texte { required property var modelData; width: det.width; text: "• " + modelData.nom + " " + modelData.texte + "." } }
                        Texte { visible: !!consultation.personne.nom; width: parent.width; font.pixelSize: Theme.petit; color: Theme.violetClair; text: "Repères personnalisés, extérieurs aux sources sur l'Oracle Gé. Ils n'ont pas influencé le tirage." }
                        Titre { text: "Associations"; topPadding: 6 }
                        Texte { visible: !(det.d.associations && det.d.associations.length); width: parent.width; color: Theme.texteDoux; text: "Aucune association répertoriée entre ces cartes." }
                        Repeater {
                            model: det.d.associations ?? []
                            Rectangle {
                                id: asso
                                required property var modelData
                                readonly property bool active: plateau.surbrillance.length === 2 && plateau.surbrillance[0] === modelData.cartes[0] && plateau.surbrillance[1] === modelData.cartes[1]
                                width: det.width; height: ca.height + 18; radius: 10
                                color: active || za.containsMouse ? "#885B2FB8" : "#80160C3E"; border.color: active ? Theme.champagne : Theme.bord
                                Column {
                                    id: ca; x: 12; y: 9; width: parent.width - 24; spacing: 3
                                    Texte {
                                        width: parent.width; font.weight: Font.Bold; text: asso.modelData.noms.join(" + ")
                                        color: asso.modelData.tonalite === "favorable" ? Theme.favorable : asso.modelData.tonalite === "defavorable" ? Theme.difficile : Theme.champagne
                                    }
                                    Texte { width: parent.width; text: asso.modelData.texte }
                                    Texte { width: parent.width; font.pixelSize: Theme.petit - 1; color: Theme.texteDoux; text: (asso.modelData.statut === "documentee" ? "Association documentée" : "Association personnalisée") + (asso.modelData.voisines ? "" : ", cartes éloignées") }
                                }
                                MouseArea { id: za; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: plateau.surbrillance = asso.active ? [] : asso.modelData.cartes }
                            }
                        }
                        Titre { visible: !!(det.d.tensions && det.d.tensions.length); text: "Contradictions"; topPadding: 6 }
                        Repeater {
                            model: det.d.tensions ?? []
                            Texte {
                                id: tens
                                required property var modelData
                                width: det.width; text: "• " + modelData.noms.join(" face à "); color: Theme.difficile
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: plateau.surbrillance = tens.modelData.cartes }
                            }
                        }
                        Titre { text: "Cartes posées"; topPadding: 6 }
                        Repeater {
                            model: page.tirage.cartes
                            Texte {
                                required property var modelData
                                width: det.width; textFormat: Text.StyledText
                                text: "<b>" + modelData.nom + "</b>" + (modelData.envers ? " (à l'envers)" : "") + " · " + modelData.titre + "<br>" + modelData.texte
                            }
                        }
                    }
                }
            }
            // ---- Discussion
            ColumnLayout {
                visible: page.onglet === "discussion"
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: 9
                ListView {
                    id: fil
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true; spacing: 9
                    model: consultation.echanges
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: Defilement {}
                    onModelChanged: Qt.callLater(positionViewAtEnd)
                    delegate: Item {
                        id: bulle
                        required property var modelData
                        readonly property bool moi: modelData.role === "user"
                        width: ListView.view.width - 10; height: fond.height
                        Rectangle {
                            id: fond
                            width: bulle.moi ? Math.min(parent.width * 0.88, mesure.implicitWidth + 30) : parent.width
                            height: tb.contentHeight + 20; radius: 12
                            x: bulle.moi ? parent.width - width : 0
                            color: bulle.moi ? "#AA5B2FB8" : bulle.modelData.role === "carte" ? "#55503018" : "#80160C3E"
                            border.color: bulle.modelData.role === "carte" ? Theme.bordOr : Theme.bord
                            Text { id: mesure; visible: false; text: bulle.modelData.texte; textFormat: Text.StyledText; font: tb.font }
                            TextEdit { id: tb; x: 13; y: 10; width: fond.width - 26; text: bulle.modelData.texte || "…"; textFormat: TextEdit.RichText; wrapMode: TextEdit.Wrap; readOnly: true; selectByMouse: true; color: Theme.texte; font { family: Theme.corps; pixelSize: Theme.normal } }
                        }
                    }
                    Texte {
                        visible: fil.count === 0; anchors.centerIn: parent; width: parent.width - 60; horizontalAlignment: Text.AlignHCenter; color: Theme.texteDoux
                        text: consultation.aUneLecture ? "Posez une question sur ce tirage, ou choisissez une suggestion." : "La discussion s'ouvre après l'interprétation."
                    }
                }
                Flow {
                    Layout.fillWidth: true; spacing: 6
                    visible: consultation.aUneLecture && !page.occupe
                    Repeater {
                        model: ["Approfondis cette interprétation", "Quel est le principal obstacle ?", "Quels éléments sont favorables ?", "Reformule la synthèse", "Explique les associations"]
                        Bouton { required property string modelData; compact: true; text: modelData; onClicked: consultation.demander(modelData) }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Champ { id: demande; Layout.fillWidth: true; enabled: consultation.aUneLecture; placeholderText: "Votre question sur ce tirage"; maximumLength: 1000; onAccepted: envoyer.clicked() }
                    BoutonIcone {
                        id: envoyer
                        icone: page.occupe ? "circle-stop" : "send"; aide: page.occupe ? "Arrêter la réponse" : "Envoyer"
                        enabled: page.occupe || consultation.aUneLecture && demande.text.trim() !== ""
                        onClicked: if (page.occupe) consultation.arreter(); else if (demande.text.trim() !== "") { consultation.demander(demande.text); demande.clear() }
                    }
                }
            }
            // ---- Cartes supplémentaires et export
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Bouton {
                    Layout.fillWidth: true; icone: "plus"; text: droite.width < 420 ? "Complément" : "Carte complémentaire"
                    enabled: page.pretALire && !page.occupe
                    aide: "Tire une carte au hasard et la rattache à la carte sélectionnée"
                    onClicked: page.physique ? ajout.ouvrir("complementaire") : page.ajouter("complementaire", 0, false)
                }
                Bouton {
                    icone: "layers"; text: page.tirage.couches ? "Recouvrir encore" : "Tout recouvrir"; visible: page.methode.couches > 0 && !page.physique
                    enabled: page.pretALire && !page.occupe && page.tirage.couches < page.methode.couches
                    aide: "Pose une carte sur chaque lettre, comme le demande la méthode"
                    onClicked: { plateau.prochainDepart = Qt.point(plateau.width / 2, plateau.height + 40); consultation.recouvrirTout() }
                }
                Bouton {
                    icone: "layers"; text: "Recouvrir"; visible: page.methode.recouvrement && (page.methode.couches === 0 || page.physique)
                    enabled: page.pretALire && !page.occupe
                    aide: "Pose une nouvelle carte sur la carte sélectionnée"
                    onClicked: page.physique ? ajout.ouvrir("recouvrement") : page.ajouter("recouvrement", 0, false)
                }
                BoutonIcone { icone: "download"; aide: "Exporter cette consultation"; enabled: consultation.identifiant > 0 && !page.occupe; onClicked: racine.exporter(consultation.identifiant) }
            }
        }
    }

    // Saisie d'une carte supplémentaire issue d'un jeu physique
    Dialogue {
        id: ajout
        property string nature: ""
        titre: nature === "recouvrement" ? "Carte qui recouvre" : "Carte complémentaire"
        action: "Ajouter"
        function ouvrir(n) { nature = n; open() }
        onValide: page.ajouter(nature, choixAjout.currentValue, versAjout.checked)
        Selecteur { id: choixAjout; width: parent.width; model: donnees.cartes.filter(c => page.tirage.cartes.every(t => t.numero !== c.numero)).map(c => ({ id: c.numero, nom: c.numero + ". " + c.nom })) }
        Interrupteur { id: versAjout; text: "Carte à l'envers" }
    }

    // Agrandissement d'une carte
    Popup {
        id: zoom
        property var carte: ({})
        function ouvrir(n) { carte = page.tirage.cartes.find(c => c.numero === n) ?? {}; open() }
        parent: Overlay.overlay; anchors.centerIn: parent
        modal: true; focus: true; padding: 26
        width: Math.min(860, parent ? parent.width - 80 : 860); height: Math.min(600, parent ? parent.height - 80 : 600)
        background: Rectangle { radius: 18; color: "#F2140B3A"; border.color: Theme.bordOr }
        Overlay.modal: Rectangle { color: "#99060318" }
        enter: Transition {
            NumberAnimation { property: "scale"; from: 0.86; to: 1; duration: Theme.duree(220); easing.type: Easing.OutCubic }
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.duree(180) }
        }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.duree(140) } }
        contentItem: RowLayout {
            spacing: 28
            Image { source: zoom.carte.image ?? ""; Layout.fillHeight: true; Layout.preferredWidth: height * 0.625; mipmap: true; fillMode: Image.PreserveAspectFit; rotation: zoom.carte.envers ? 180 : 0 }
            Flickable {
                Layout.fillWidth: true; Layout.fillHeight: true; contentHeight: cz.height; clip: true
                ScrollBar.vertical: Defilement {}
                Column {
                    id: cz
                    width: parent.width - 12; spacing: 12
                    Titre { width: parent.width; text: zoom.carte.nom ?? ""; font.pixelSize: 30 * Theme.echelle }
                    Texte { width: parent.width; color: Theme.or; text: (zoom.carte.titre ?? "") + (zoom.carte.envers ? ", à l'envers" : "") }
                    Texte { width: parent.width; font.italic: true; color: Theme.texteDoux; text: zoom.carte.symbolique ?? "" }
                    Titre { text: "Dans ce tirage" }
                    Texte { width: parent.width; font.pixelSize: Theme.grand; lineHeight: 1.25; text: zoom.carte.texte ?? "" }
                    Texte { width: parent.width; color: Theme.champagne; text: zoom.carte.mots ?? "" }
                    Bouton { compact: true; icone: "book-open"; text: "Voir la fiche complète"; onClicked: { zoom.close(); racine.ouvrirCarte(zoom.carte.numero) } }
                }
            }
        }
    }
}

import QtQuick
import QtQuick.Controls.Basic

// Rappelle pour qui l'on tire les cartes, et permet d'en changer.
Button {
    id: b
    property var personne: ({})
    readonly property bool connue: !!personne.nom
    implicitHeight: 42
    hoverEnabled: true
    text: connue ? personne.nom + ", " + personne.age_texte : "Présentez-vous"
    Accessible.name: connue ? "Tirage pour " + text + ". Changer de personne" : "Renseigner la personne qui consulte"
    ToolTip.visible: hovered; ToolTip.delay: 400
    ToolTip.text: connue ? "Changer de personne ou corriger ses informations" : "Nom ou prénom, date et pays de naissance"
    contentItem: Item {
        Icone { id: ic; nom: b.connue ? "users" : "pencil"; taille: 19; x: 4; anchors.verticalCenter: parent.verticalCenter }
        Texte { anchors { left: ic.right; leftMargin: 9; right: parent.right; verticalCenter: parent.verticalCenter } text: b.connue && b.width < 160 ? b.personne.nom : b.text; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.DemiBold; color: b.connue ? Theme.texte : Theme.champagne }
    }
    background: Rectangle {
        radius: 10; color: b.connue ? (b.hovered ? "#885B2FB8" : "#99150C3C") : "#AA5B2FB8"
        border { width: b.activeFocus || !b.connue ? 1.5 : 1; color: b.activeFocus ? Theme.champagne : b.connue ? Theme.bordOr : Theme.or }
    }
}

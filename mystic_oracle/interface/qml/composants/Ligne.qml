import QtQuick
import QtQuick.Layouts

// Réglage : intitulé, explication facultative et commandes.
ColumnLayout {
    id: l
    property string nom
    property string aide
    default property alias contenu: dedans.data
    Layout.fillWidth: true; spacing: 6
    Texte { text: l.nom; font.weight: Font.DemiBold; Layout.fillWidth: true }
    Texte { visible: l.aide !== ""; text: l.aide; color: Theme.texteDoux; font.pixelSize: Theme.petit; Layout.fillWidth: true }
    RowLayout { id: dedans; Layout.fillWidth: true; spacing: 10 }
}

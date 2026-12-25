import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "../composants"

Item {
    id: page
    property var s: donnees.statistiques()
    onVisibleChanged: if (visible) s = donnees.statistiques()
    component Barres: Panneau {
        id: bg
        property string titre
        property var valeurs: []
        readonly property int maxi: Math.max(1, ...valeurs.map(v => v.nombre))
        Layout.fillWidth: true; Layout.preferredWidth: 10; Layout.alignment: Qt.AlignTop
        implicitHeight: cb.height + 36
        Column {
            id: cb
            x: 18; y: 18; width: parent.width - 36; spacing: 9
            Titre { text: bg.titre; bottomPadding: 4 }
            Repeater {
                model: bg.valeurs
                Item {
                    id: li
                    required property var modelData
                    width: cb.width; height: 26
                    Texte { width: 172; elide: Text.ElideRight; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter; text: li.modelData.nom }
                    Rectangle { x: 182; height: 14; radius: 7; anchors.verticalCenter: parent.verticalCenter; width: Math.max(8, (parent.width - 222) * li.modelData.nombre / bg.maxi); color: Theme.violetClair; visible: li.modelData.nombre > 0 }
                    Texte { anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: li.modelData.nombre; font.weight: Font.Bold }
                }
            }
        }
    }
    Flickable {
        anchors.fill: parent; contentHeight: col.height; clip: true; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: Defilement {}
        ColumnLayout {
            id: col
            width: parent.width - 12; spacing: 14
            Texte { Layout.fillWidth: true; color: Theme.texteDoux; text: "Ces chiffres décrivent vos tirages. Ils ne mesurent aucune réussite divinatoire : dans un tirage au hasard, chaque carte a autant de chances que les autres d'être tirée." }
            RowLayout {
                Layout.fillWidth: true; spacing: 14
                Repeater {
                    model: [["Consultations", page.s.consultations], ["Cartes tirées", page.s.cartes_tirees], ["Favoris", page.s.favoris], ["Pages de journal", page.s.journal]]
                    Panneau {
                        id: tu
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 10; implicitHeight: 96
                        Column {
                            anchors.centerIn: parent
                            Titre { text: tu.modelData[1]; font.pixelSize: 34 * Theme.echelle; anchors.horizontalCenter: parent.horizontalCenter }
                            Texte { text: tu.modelData[0]; color: Theme.texteDoux; anchors.horizontalCenter: parent.horizontalCenter }
                        }
                    }
                }
            }
            Texte { visible: !page.s.consultations; Layout.fillWidth: true; Layout.topMargin: 40; horizontalAlignment: Text.AlignHCenter; text: "Réalisez un premier tirage pour voir apparaître vos statistiques."; color: Theme.texteDoux }
            GridLayout {
                visible: page.s.consultations > 0; Layout.fillWidth: true; columns: page.width > 860 ? 2 : 1; columnSpacing: 14; rowSpacing: 14
                Barres { titre: "Méthodes utilisées"; valeurs: page.s.methodes }
                Barres { titre: "Domaines des questions"; valeurs: page.s.domaines }
                Barres { titre: "Cartes les plus tirées"; valeurs: page.s.cartes }
                Barres { titre: "Consultations par mois"; valeurs: page.s.mois }
                Barres { titre: "Tonalité des cartes"; valeurs: [{ nom: "Favorables", nombre: page.s.tons.favorable }, { nom: "Neutres", nombre: page.s.tons.neutre }, { nom: "Difficiles", nombre: page.s.tons.defavorable }] }
            }
        }
    }
}

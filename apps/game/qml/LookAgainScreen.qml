// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

// The sums that were missed, each with its answer and a picture of it. It opens from the level-clear and the game-over
// card, where no timer runs, and nothing on it has to be done.
ScreenFrame {
    id: root

    required property GameController game

    title: qsTr("LOOK AGAIN")
    titleSize: 40
    titleSpacing: 2
    designHeight: 780
    columnSpacing: 14

    Repeater {
        model: root.game.missedSums

        ComicCard {
            id: card

            required property int index
            required property var modelData

            objectName: "missedSum" + index
            Layout.fillWidth: true
            Layout.preferredHeight: 200 * root.unit
            borderWidth: Theme.outlineLarge * root.unit
            radius: Theme.radiusLarge * root.unit
            shadowOffset: Theme.shadowSmall * root.unit
            Accessible.role: Accessible.StaticText
            Accessible.name: Theme.spokenSum(modelData)

            Text {
                id: sentence

                objectName: "missedSumText" + card.index
                anchors.horizontalCenter: parent.horizontalCenter
                y: 12 * root.unit
                width: Math.min(implicitWidth, parent.width - 32 * root.unit)
                fontSizeMode: Text.HorizontalFit
                text: card.modelData.map(part => Theme.operatorGlyph(part)).join(" ")
                color: Theme.ink
                font.family: Theme.bodyFont
                font.pixelSize: 32 * root.unit
                Accessible.ignored: true
            }

            SumPicture {
                objectName: "sumPicture" + card.index
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.leftMargin: 20 * root.unit
                anchors.rightMargin: 20 * root.unit
                anchors.bottomMargin: 18 * root.unit
                height: 112 * root.unit
                unit: root.unit
                parts: card.modelData
            }
        }
    }

    Item {
        Layout.fillHeight: true
    }
}

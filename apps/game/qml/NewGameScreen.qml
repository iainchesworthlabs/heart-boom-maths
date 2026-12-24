// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

// The page that PLAY and NEW GAME open: the world, the mode and the level of the game to start. There is no board for it
// yet: it is built from the components the boards already use.
//
// It opens on what was played last, so a second game is two taps. A level can be selected when the player has cleared it
// in that world (level 1 always); the others are grey. Which ones those are is the controller's to say (`worlds`).
ScreenFrame {
    id: root

    required property GameController game

    property int world: game.world
    property int mode: game.mode
    property int level: Math.max(1, Math.min(game.startLevel, highestCleared))

    readonly property int highestCleared: game.worlds[world].highestCleared

    readonly property var worldChoices: [
        {
            value: GameController.Sums,
            name: "sums",
            label: qsTr("SUMS"),
            signs: "+ −"
        },
        {
            value: GameController.NumberBonds,
            name: "numberBonds",
            label: qsTr("NUMBER BONDS"),
            signs: "? + ?"
        },
        {
            value: GameController.TimesTables,
            name: "timesTables",
            label: qsTr("TIMES TABLES"),
            signs: "×"
        },
        {
            value: GameController.Sharing,
            name: "sharing",
            label: qsTr("SHARING"),
            signs: "÷"
        }
    ]
    readonly property var modeChoices: [
        {
            value: GameController.Classic,
            name: "classic",
            label: qsTr("BOMB"),
            note: qsTr("%1 sums in each level. Beat the timer.").arg(root.game.firstLevelQuestions)
        },
        {
            value: GameController.Calm,
            name: "calm",
            label: qsTr("CALM"),
            note: qsTr("No timer and no points. You get coins.")
        },
        {
            value: GameController.Rush,
            name: "rush",
            label: qsTr("RUSH"),
            note: qsTr("One timer of %1 seconds. Do as many sums as you can.").arg(root.game.rushSeconds)
        }
    ]

    // A level that is not open in the new world goes back to level 1.
    function selectWorld(value) {
        root.world = value;
        if (root.level > Math.max(1, root.highestCleared)) {
            root.level = 1;
        }
    }

    title: qsTr("NEW GAME")
    titleSize: 40
    titleSpacing: 2
    designHeight: 740
    columnSpacing: 10

    component Heading: Text {
        Layout.fillWidth: true
        color: Theme.ink
        font.family: Theme.displayFont
        font.pixelSize: 26 * root.unit
        font.letterSpacing: 1 * root.unit
        Accessible.role: Accessible.Heading
    }

    component Note: Text {
        Layout.fillWidth: true
        // Two lines are always kept, so the page does not move when a choice changes the text.
        Layout.preferredHeight: 40 * root.unit
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        wrapMode: Text.WordWrap
        color: Theme.ink
        font.family: Theme.bodyFont
        font.pixelSize: 17 * root.unit
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 2
        columnSpacing: 12 * root.unit
        rowSpacing: 12 * root.unit

        Repeater {
            model: root.worldChoices

            PickButton {
                id: worldButton

                required property var modelData

                objectName: "world_" + modelData.name
                Layout.fillWidth: true
                Layout.preferredWidth: 0
                Layout.preferredHeight: 74 * root.unit
                unit: root.unit
                picked: root.world === modelData.value
                accessibleName: modelData.label
                radius: 18 * root.unit
                onClicked: root.selectWorld(modelData.value)

                Column {
                    anchors.centerIn: parent

                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: worldButton.modelData.signs
                        color: worldButton.textColor
                        font.family: Theme.bodyFont
                        font.pixelSize: 24 * root.unit
                        Accessible.ignored: true
                    }
                    Text {
                        objectName: "worldLabel"
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: worldButton.modelData.label
                        color: worldButton.textColor
                        font.family: Theme.displayFont
                        font.pixelSize: 24 * root.unit
                        font.letterSpacing: 1 * root.unit
                        Accessible.ignored: true
                    }
                }
            }
        }
    }

    Heading {
        text: qsTr("MODE")
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 12 * root.unit

        Repeater {
            model: root.modeChoices

            PickButton {
                required property var modelData

                objectName: "mode_" + modelData.name
                Layout.fillWidth: true
                Layout.preferredWidth: 0
                Layout.preferredHeight: Math.max(44, 52 * root.unit)
                unit: root.unit
                picked: root.mode === modelData.value
                text: modelData.label
                pixelSize: 26 * root.unit
                letterSpacing: 1 * root.unit
                radius: 16 * root.unit
                onClicked: root.mode = modelData.value
            }
        }
    }

    Note {
        objectName: "modeNote"
        text: root.modeChoices.find(choice => choice.value === root.mode).note
    }

    Heading {
        text: qsTr("LEVEL")
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 6
        columnSpacing: 8 * root.unit
        rowSpacing: 10 * root.unit

        Repeater {
            model: root.game.campaignLevels

            PickButton {
                required property int index
                readonly property int number: index + 1

                objectName: "level_" + number
                Layout.fillWidth: true
                Layout.preferredWidth: 0
                Layout.preferredHeight: Math.max(44, 50 * root.unit)
                unit: root.unit * 0.8
                enabled: number === 1 || number <= root.highestCleared
                picked: root.level === number
                text: String(number)
                accessibleName: qsTr("Level %1, %2").arg(number).arg(root.game.levelText(root.world, number))
                pixelSize: 26 * root.unit
                radius: 14 * root.unit
                onClicked: root.level = number
            }
        }
    }

    Note {
        objectName: "levelNote"
        text: {
            const words = qsTr("Level %1: %2.").arg(root.level).arg(root.game.levelText(root.world, root.level));
            return root.highestCleared > 0 ? words : words + " " + qsTr("Complete a level to open it here.");
        }
    }

    Item {
        Layout.fillHeight: true
    }

    ComicButton {
        objectName: "startButton"
        Layout.fillWidth: true
        Layout.preferredHeight: 80 * root.unit
        variant: "danger"
        text: qsTr("START")
        pixelSize: 48 * root.unit
        letterSpacing: 3
        borderWidth: Theme.outlineLarge
        radius: Theme.radiusLarge
        shadowOffset: Theme.shadowLarge * root.unit
        onClicked: root.game.startGame(root.level, root.mode, root.world)
    }
}

// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick

// A whole number sentence as a picture, for the look-again page.
//
// Times and divide are rows of dots: 3 × 4 is 3 rows of 4, and 12 ÷ 3 is 12 dots shared into 3 rows. Add and take away are
// two bars of one length. The upper one holds the numbers that are added. The lower one holds what they make, and when
// something is taken away, what is left beside what is taken (with a dashed outline). A bar of 20 or less is marked off in
// ones, so it can be counted.
Item {
    id: root

    // The sentence with its answer in place: ["7", "+", "8", "=", "15"].
    property var parts: []
    property real unit: 1

    readonly property var numbers: parts.filter(part => !Theme.isOperator(part)).map(Number)
    readonly property var signs: parts.filter(part => Theme.isOperator(part) && part !== "=")
    readonly property bool dots: signs[0] === "×" || signs[0] === "÷"

    readonly property int rows: dots ? (signs[0] === "×" ? numbers[0] : numbers[1]) : 0
    readonly property int columns: dots ? (signs[0] === "×" ? numbers[1] : numbers[2]) : 0

    readonly property var terms: numbers.slice(0, -1)
    readonly property int result: numbers.length > 0 ? numbers[numbers.length - 1] : 0
    readonly property var added: terms.filter((term, i) => i === 0 || signs[i - 1] === "+")
    readonly property var taken: terms.filter((term, i) => i > 0 && signs[i - 1] === "-")
    readonly property int whole: added.reduce((sum, term) => sum + term, 0)

    Accessible.ignored: true

    Grid {
        id: grid

        readonly property real pitch: Math.min(root.width / Math.max(1, root.columns), root.height / Math.max(1, root.rows), 26 * root.unit)

        objectName: "dotGrid"
        anchors.centerIn: parent
        visible: root.dots
        columns: Math.max(1, root.columns)

        Repeater {
            model: root.rows * root.columns

            Item {
                width: grid.pitch
                height: grid.pitch

                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * 0.72
                    height: width
                    radius: width / 2
                    color: Theme.blue
                    border.width: Math.max(1, width * 0.12)
                    border.color: Theme.ink
                }
            }
        }
    }

    component Bar: Row {
        id: bar

        // Each piece: its number, and whether it is taken away.
        property var pieces: []
        property color firstColor
        property color otherColor

        // A small piece beside a large one still has room for its number.
        readonly property real least: 34 * root.unit
        readonly property real spare: width - least * pieces.length
        readonly property int total: pieces.reduce((sum, piece) => sum + piece.value, 0)
        // Cells of one size need no least width: they are counted.
        readonly property bool counted: root.whole <= 20

        height: 46 * root.unit

        Repeater {
            model: bar.pieces

            Item {
                id: piece

                required property int index
                required property var modelData

                width: bar.counted ? bar.width * modelData.value / Math.max(1, bar.total) : bar.least + bar.spare * modelData.value / Math.max(1, bar.total)
                height: bar.height

                Rectangle {
                    anchors.fill: parent
                    visible: !piece.modelData.taken
                    color: piece.index === 0 ? bar.firstColor : bar.otherColor
                    border.width: 3 * root.unit
                    border.color: Theme.ink
                }
                DashedBox {
                    anchors.fill: parent
                    visible: piece.modelData.taken
                    lineColor: Theme.ink
                    lineWidth: 3 * root.unit
                    radius: 0
                }
                Repeater {
                    model: bar.counted ? Math.max(0, piece.modelData.value - 1) : 0

                    Rectangle {
                        required property int index

                        x: (index + 1) * piece.width / piece.modelData.value - width / 2
                        y: piece.height - height
                        width: 2 * root.unit
                        height: 12 * root.unit
                        color: Theme.ink
                    }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: (bar.counted ? 0.36 : 0.5) * parent.height - height / 2
                    text: Theme.formatNumber(piece.modelData.value)
                    color: Theme.ink
                    font.family: Theme.bodyFont
                    font.pixelSize: 19 * root.unit
                }
            }
        }
    }

    Column {
        objectName: "bars"
        anchors.centerIn: parent
        visible: !root.dots
        width: parent.width
        spacing: 6 * root.unit

        Bar {
            width: parent.width
            firstColor: Theme.orange
            otherColor: Theme.white
            pieces: root.dots ? [] : root.added.map(value => ({
                        value: value,
                        taken: false
                    }))
        }
        Bar {
            width: parent.width
            firstColor: Theme.green
            otherColor: Theme.green
            pieces: root.dots ? [] : [
                {
                    value: root.taken.length > 0 ? root.result : root.whole,
                    taken: false
                }
            ].concat(root.taken.map(value => ({
                        value: value,
                        taken: true
                    }))).filter(piece => piece.value > 0)
        }
    }
}

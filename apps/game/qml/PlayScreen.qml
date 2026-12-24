// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

// The play screen (boards CP2 to CP5, CP9, CP10 and CP13). It draws what the controller exposes and what AnswerFeedback
// holds, and works out no rule.
//
// The core deals the next question the moment an answer is given, so for the second that a right or wrong answer is held
// the screen draws the held question and tiles from `feedback` instead of the live ones. The timer, the points and the
// coins are always the live ones. Taps are ignored while an answer is held, because the tiles on screen are no longer the
// ones the core is asking about.
//
// Calm has no timer and no score, so the heart, the fuse, the points and the multiplier are left out.
//
// Three arrangements, chosen from the size of the window: compact (a phone), portrait (a tablet) and landscape (a desktop
// window, with the stats in a left panel and the tiles in one row).
Item {
    id: root

    required property GameController game
    required property AnswerFeedback feedback

    readonly property string mode: Theme.sizeClassFor(width) === "compact" ? "compact" : (width >= height ? "landscape" : "portrait")

    // ---- What is on screen ---------------------------------------------------------------------------------------
    readonly property bool rightHeld: feedback.kind === AnswerFeedback.Right
    readonly property bool wrongHeld: feedback.kind === AnswerFeedback.Wrong
    readonly property bool holding: rightHeld || wrongHeld
    readonly property bool boomed: feedback.kind === AnswerFeedback.Boom
    readonly property bool playing: game.state === GameController.Playing
    readonly property bool alertShown: game.alert && playing

    // The multiplier has just stepped up.
    signal streakStepped

    readonly property var shownParts: holding ? feedback.parts : game.questionParts
    readonly property var shownTiles: holding ? feedback.tiles : game.tiles
    readonly property int shownRemoved: holding ? feedback.removedTiles : game.removedTiles
    readonly property int shownQuestionNumber: holding || boomed ? feedback.questionNumber : game.questionNumber
    // The number that landed in the slot, while a right answer is held.
    readonly property string slotValue: rightHeld && feedback.chosenTile >= 0 && feedback.chosenTile < feedback.tiles.length ? String(feedback.tiles[feedback.chosenTile]) : ""

    readonly property var tileLooks: [tileLook(0), tileLook(1), tileLook(2), tileLook(3)]
    readonly property string hurryText: game.secondsLeft === 1 ? qsTr("BE FAST! 1 SECOND!") : qsTr("BE FAST! %1 SECONDS!").arg(game.secondsLeft)
    readonly property string flashText: wrongHeld && feedback.secondsDelta !== 0 ? "−" + Math.abs(feedback.secondsDelta) + qsTr(" s") : ""
    readonly property string gainText: rightHeld && feedback.secondsDelta > 0 ? "+" + feedback.secondsDelta + qsTr(" s") : ""
    readonly property real ticksTotal: Math.max(1, game.ticksTotal)
    readonly property real fuseFraction: game.ticksLeft / ticksTotal
    readonly property real fuseAlertFraction: game.alertTicks / ticksTotal
    readonly property real fuseLostFraction: wrongHeld ? Math.abs(feedback.secondsDelta) * game.ticksPerSecond / ticksTotal : 0
    readonly property int walletDelta: game.hintUsed ? -game.hintCost : 0
    readonly property string modeTag: {
        switch (game.mode) {
        case GameController.Calm:
            return qsTr("CALM");
        case GameController.Rush:
            return qsTr("RUSH");
        default:
            return "";
        }
    }
    readonly property bool hintEnabled: playing && !holding && game.hintAvailable

    function tileLook(position) {
        if (((shownRemoved >> position) & 1) !== 0) {
            return "gone";
        }
        if (wrongHeld) {
            return position === feedback.chosenTile ? "wrong" : (position === feedback.correctTile ? "right" : "dimmed");
        }
        if (rightHeld) {
            return position === feedback.chosenTile ? "right" : "dimmed";
        }
        return "normal";
    }

    PlayMetrics {
        id: sizes

        mode: root.mode
    }

    HalftoneBackground {
        anchors.fill: parent
        gridSize: sizes.dotGrid
        dotRadius: sizes.dotRadius
    }

    // The screen shakes when the bomb goes off.
    Item {
        id: stage

        width: parent.width
        height: parent.height

        property real shakeX: 0

        transform: Translate {
            x: stage.shakeX
        }

        SequentialAnimation {
            running: root.boomed

            NumberAnimation {
                target: stage
                property: "shakeX"
                to: 14
                duration: 50
            }
            NumberAnimation {
                target: stage
                property: "shakeX"
                to: -14
                duration: 90
            }
            NumberAnimation {
                target: stage
                property: "shakeX"
                to: 9
                duration: 80
            }
            NumberAnimation {
                target: stage
                property: "shakeX"
                to: -6
                duration: 70
            }
            NumberAnimation {
                target: stage
                property: "shakeX"
                to: 0
                duration: 60
            }
        }

        // The arrangement follows the size of the window.
        Loader {
            id: arrangement

            objectName: "arrangement"
            anchors.fill: parent
            sourceComponent: sizes.wide ? wideArrangement : columnArrangement
        }
    }

    // Phone and tablet: one column.
    Component {
        id: columnArrangement

        ColumnLayout {
            objectName: "columnLayout"
            anchors.fill: parent
            anchors.topMargin: Math.min(sizes.paddingTop, root.height * 0.07)
            anchors.leftMargin: sizes.paddingSide
            anchors.rightMargin: sizes.paddingSide
            anchors.bottomMargin: Math.min(sizes.paddingBottom, root.height * 0.05)
            // The alert adds a banner, and on some windows (a tablet in portrait, a short phone) the column then does not
            // fit. Each gap is a spacer that can shrink to `gapMin`, and so can the question card and the tiles; every
            // other part keeps its height. A window with room for it keeps the board's gaps.
            spacing: 0

            PlayTopBar {
                Layout.fillWidth: true
                Layout.minimumHeight: implicitHeight
                metrics: sizes
                level: root.game.level
                endless: root.game.endless
                questionNumber: root.shownQuestionNumber
                questionsPerLevel: root.game.questionsPerLevel
                modeTag: root.modeTag
                onPauseClicked: root.game.pause()
            }

            PlayGap {
                metrics: sizes
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.minimumHeight: implicitHeight
                spacing: sizes.rowGap

                PlayHeart {
                    visible: root.game.timed
                    Layout.alignment: Qt.AlignVCenter
                    size: sizes.heartSize
                    secondsLeft: root.game.secondsLeft
                    alert: root.alertShown
                    boom: root.boomed
                    flashText: root.flashText
                }

                PlayStats {
                    scored: root.game.timed
                    Layout.fillWidth: true
                    metrics: sizes
                    points: root.game.points
                    multiplier: root.game.multiplier
                    multiplierBefore: root.wrongHeld ? root.feedback.multiplierBefore : root.game.multiplier
                    wallet: root.game.wallet
                    walletDelta: root.walletDelta
                }
            }

            PlayGap {
                metrics: sizes
            }

            PlayFuse {
                visible: root.game.timed
                Layout.fillWidth: true
                Layout.preferredHeight: sizes.fuseHeight + (root.gainText !== "" ? sizes.gainReserve : 0)
                Layout.minimumHeight: Layout.preferredHeight
                metrics: sizes
                fraction: root.fuseFraction
                alertFraction: root.fuseAlertFraction
                alert: root.alertShown
                lostFraction: root.fuseLostFraction
                secondsLeft: root.game.secondsLeft
                gainText: root.gainText
            }

            PlayGap {
                metrics: sizes
                visible: root.game.timed
            }

            FeedbackTag {
                objectName: "alertBanner"
                Layout.fillWidth: true
                Layout.minimumHeight: implicitHeight
                visible: root.alertShown
                tone: "alert"
                text: root.hurryText
                pixelSize: sizes.bannerFont
                borderWidth: sizes.bannerBorder
                shadowOffset: sizes.bannerShadow
            }

            PlayGap {
                metrics: sizes
                visible: root.alertShown
            }

            // The question, with the hint button or the line that follows an answer under it, centred in what is left.
            Item {
                id: middle

                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: card.maximumHeight + sizes.messageGap + sizes.hintHeight
                Layout.minimumHeight: card.minimumHeight + sizes.messageGap + sizes.hintHeight

                Column {
                    anchors.centerIn: parent
                    width: parent.width
                    spacing: sizes.messageGap

                    QuestionCard {
                        id: card

                        objectName: "questionCard"
                        // The room it would like, and the least it can do with; it takes what the middle has between them.
                        readonly property real maximumHeight: contentHeight + 2 * (multiLine ? sizes.cardPaddingYMulti : sizes.cardPaddingY) + 2 * sizes.cardBorder
                        readonly property real minimumHeight: Math.min(maximumHeight, contentHeight + 2 * sizes.cardPaddingMin + 2 * sizes.cardBorder)

                        width: parent.width
                        height: Math.max(minimumHeight, Math.min(maximumHeight, middle.height - sizes.messageGap - sizes.hintHeight))
                        parts: root.shownParts
                        slotValue: root.slotValue
                        fontSize: sizes.cardFont
                        multiLineFontSize: sizes.cardFontMulti
                        slotWidth: sizes.slotWidth
                        slotHeight: sizes.slotHeight
                        slotBorder: sizes.slotBorder
                        slotRadius: sizes.slotRadius
                        partSpacing: multiLine ? sizes.partSpacingMulti : sizes.partSpacing
                        borderWidth: sizes.cardBorder
                        radius: sizes.cardRadius
                        shadowOffset: sizes.cardShadow
                    }

                    Item {
                        width: parent.width
                        height: sizes.hintHeight

                        PlayHint {
                            objectName: "hintButton"
                            anchors.centerIn: parent
                            visible: !root.holding && !root.boomed
                            metrics: sizes
                            cost: root.game.hintCost
                            used: root.game.hintUsed
                            removedCount: Theme.bitCount(root.game.removedTiles)
                            enabled: root.hintEnabled
                            onClicked: root.game.useHint()
                        }

                        FeedbackTag {
                            objectName: "wrongTag"
                            anchors.centerIn: parent
                            visible: root.wrongHeld
                            tone: "wrong"
                            text: qsTr("THE ANSWER IS %1").arg(root.feedback.correctValue)
                            pixelSize: sizes.bannerFont
                            borderWidth: sizes.bannerBorder
                            shadowOffset: sizes.bannerShadow
                        }

                        FeedbackTag {
                            objectName: "rightTag"
                            anchors.centerIn: parent
                            visible: root.rightHeld
                            tone: "right"
                            text: root.feedback.points > 0 ? "+" + root.feedback.points : qsTr("CORRECT!")
                            pixelSize: sizes.bannerFont
                            borderWidth: sizes.bannerBorder
                            shadowOffset: sizes.bannerShadow
                        }
                    }
                }
            }

            PlayGap {
                metrics: sizes
            }

            AnswerGrid {
                objectName: "answerGrid"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: 2 * sizes.tileHeight + sizes.tileGap
                Layout.minimumHeight: 2 * sizes.tileMinHeight + sizes.tileGap
                Layout.maximumHeight: 2 * sizes.tileHeight + sizes.tileGap
                metrics: sizes
                values: root.shownTiles
                looks: root.tileLooks
                interactive: root.playing && !root.holding
                onAnswered: position => root.game.answer(position)
            }
        }
    }

    // Desktop window: a left panel and the tiles in one row.
    Component {
        id: wideArrangement

        ColumnLayout {
            objectName: "wideLayout"
            anchors.fill: parent
            anchors.topMargin: sizes.paddingTop
            anchors.leftMargin: sizes.paddingSide
            anchors.rightMargin: sizes.paddingSide
            anchors.bottomMargin: sizes.paddingBottom
            spacing: sizes.gap

            PlayTopBar {
                Layout.fillWidth: true
                metrics: sizes
                level: root.game.level
                endless: root.game.endless
                questionNumber: root.shownQuestionNumber
                questionsPerLevel: root.game.questionsPerLevel
                modeTag: root.modeTag
                onPauseClicked: root.game.pause()
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: sizes.columnGap

                ComicCard {
                    Layout.preferredWidth: sizes.panelWidth
                    Layout.fillHeight: true
                    borderWidth: sizes.cardBorder
                    radius: sizes.cardRadius
                    shadowOffset: sizes.cardShadow

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: sizes.panelPadding
                        spacing: sizes.panelGap

                        PlayHeart {
                            visible: root.game.timed
                            Layout.alignment: Qt.AlignHCenter
                            size: sizes.heartSize
                            secondsLeft: root.game.secondsLeft
                            alert: root.alertShown
                            boom: root.boomed
                            flashText: root.flashText
                        }

                        PlayFuse {
                            visible: root.game.timed
                            Layout.fillWidth: true
                            Layout.preferredHeight: sizes.fuseHeight + (root.gainText !== "" ? sizes.gainReserve : 0)
                            metrics: sizes
                            fraction: root.fuseFraction
                            alertFraction: root.fuseAlertFraction
                            alert: root.alertShown
                            lostFraction: root.fuseLostFraction
                            secondsLeft: root.game.secondsLeft
                            gainText: root.gainText
                        }

                        PlayStats {
                            scored: root.game.timed
                            Layout.fillWidth: true
                            metrics: sizes
                            plainPoints: true
                            points: root.game.points
                            multiplier: root.game.multiplier
                            multiplierBefore: root.wrongHeld ? root.feedback.multiplierBefore : root.game.multiplier
                            wallet: root.game.wallet
                            walletDelta: root.walletDelta
                        }

                        Item {
                            Layout.fillHeight: true
                        }

                        PlayHint {
                            objectName: "hintButton"
                            Layout.fillWidth: true
                            metrics: sizes
                            cost: root.game.hintCost
                            used: root.game.hintUsed
                            removedCount: Theme.bitCount(root.game.removedTiles)
                            enabled: root.hintEnabled
                            onClicked: root.game.useHint()
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: sizes.gap

                    FeedbackTag {
                        objectName: "alertBanner"
                        Layout.fillWidth: true
                        visible: root.alertShown
                        tone: "alert"
                        text: root.hurryText
                        pixelSize: sizes.bannerFont
                        borderWidth: sizes.bannerBorder
                        shadowOffset: sizes.bannerShadow
                    }

                    QuestionCard {
                        objectName: "questionCard"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        parts: root.shownParts
                        slotValue: root.slotValue
                        fontSize: sizes.cardFont
                        multiLineFontSize: sizes.cardFontMulti
                        slotWidth: sizes.slotWidth
                        slotHeight: sizes.slotHeight
                        slotBorder: sizes.slotBorder
                        slotRadius: sizes.slotRadius
                        partSpacing: multiLine ? sizes.partSpacingMulti : sizes.partSpacing
                        borderWidth: sizes.cardBorder
                        radius: sizes.cardRadius
                        shadowOffset: sizes.cardShadow

                        FeedbackTag {
                            objectName: "wrongTag"
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 22
                            visible: root.wrongHeld
                            tone: "wrong"
                            text: qsTr("THE ANSWER IS %1").arg(root.feedback.correctValue)
                            pixelSize: sizes.bannerFont
                            borderWidth: sizes.bannerBorder
                            shadowOffset: sizes.bannerShadow
                        }

                        FeedbackTag {
                            objectName: "rightTag"
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 22
                            visible: root.rightHeld
                            tone: "right"
                            text: root.feedback.points > 0 ? "+" + root.feedback.points : qsTr("CORRECT!")
                            pixelSize: sizes.bannerFont
                            borderWidth: sizes.bannerBorder
                            shadowOffset: sizes.bannerShadow
                        }
                    }

                    AnswerGrid {
                        objectName: "answerGrid"
                        Layout.fillWidth: true
                        metrics: sizes
                        values: root.shownTiles
                        looks: root.tileLooks
                        interactive: root.playing && !root.holding
                        onAnswered: position => root.game.answer(position)
                    }
                }
            }
        }
    }

    // The red frame of the alert and the white flash of a multiplier step are not drawn here: they cover the whole window,
    // under the cut-out and the home indicator, and this screen is laid out inside the safe area. AppShell hands them up
    // (`alertShown`, `streakStepped`) and AlertFrame draws them.
    Connections {
        target: root.feedback

        function onHeldChanged() {
            if (root.feedback.multiplierRose) {
                root.streakStepped();
            }
        }
    }

    Shortcut {
        sequence: "Esc"
        enabled: root.playing
        onActivated: root.game.pause()
    }
}

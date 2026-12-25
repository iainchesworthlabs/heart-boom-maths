// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

// About (board CP15): the version and build, the support address, the font licences, and four rows: Licence and Third-party
// notices open a text that scrolls over this screen, and Privacy policy and Source code ask the controller to open a web
// address, which puts the parental gate in front of it. Nothing here opens an address itself.
//
// Five taps on the version show a fifth row, Developer, for the people who work on the game. The controller puts the
// parental gate in front of that page too.
//
// A focus scope: the shell gives the screen the keyboard, and the scope passes it on to the frame (or to the text viewer
// while one is open), so the Android back key reaches the screen that is on top.
FocusScope {
    id: root

    required property GameController game

    // The text on show over this screen: "" for none, "licence" or "notices".
    property string viewer: ""

    // The taps on the version so far, and how many show the Developer row. It is hidden again when About closes.
    property int versionTaps: 0
    readonly property int developerTaps: 5
    readonly property bool developerShown: root.game.developer !== null && root.versionTaps >= root.developerTaps

    signal backClicked

    readonly property var info: game.buildInfo

    onViewerChanged: {
        if (root.viewer !== "") {
            viewerScreen.flick.forceActiveFocus();
        } else {
            frame.forceActiveFocus();
        }
    }

    function openLicence() {
        root.viewer = "licence";
    }

    function openNotices() {
        root.viewer = "notices";
    }

    ScreenFrame {
        id: frame

        anchors.fill: parent
        focus: true
        title: qsTr("ABOUT")
        designHeight: 832
        columnSpacing: 14
        escapeEnabled: root.viewer === ""
        onBackClicked: root.backClicked()

        Flickable {
            id: flick

            objectName: "aboutFlick"
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: width
            contentHeight: column.implicitHeight + 8 * frame.unit
            boundsBehavior: Flickable.StopAtBounds
            interactive: contentHeight > height
            // The Developer row is the last one, below the window on a phone, so the list goes to it when it shows.
            onContentHeightChanged: {
                if (root.developerShown) {
                    contentY = Math.max(0, contentHeight - height);
                }
            }

            // A window too short for every row scrolls, and this bar says there is more below. It sits on the Flickable
            // itself, not on its content, and is white with an ink outline so it shows over the cards' shadows too.
            Rectangle {
                objectName: "aboutScrollBar"
                parent: flick
                visible: flick.interactive
                z: 1
                x: flick.width - width - 1
                y: flick.contentHeight > flick.height ? (flick.height - height) * flick.contentY / (flick.contentHeight - flick.height) : 0
                width: 9
                height: Math.max(32, flick.height * flick.height / Math.max(1, flick.contentHeight))
                radius: 4.5
                color: Theme.white
                border.width: 2
                border.color: Theme.ink
            }

            ColumnLayout {
                id: column

                // The shadows of the cards reach past the column on the right and below.
                width: flick.width - 8 * frame.unit
                spacing: 12 * frame.unit

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 14 * frame.unit

                    HeartBomb {
                        objectName: "aboutHeart"
                        size: 64 * frame.unit
                        showSeconds: false
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2 * frame.unit

                        Text {
                            objectName: "aboutName"
                            Layout.fillWidth: true
                            text: root.info.appName.toUpperCase()
                            elide: Text.ElideRight
                            color: Theme.ink
                            font.family: Theme.displayFont
                            font.pixelSize: 30 * frame.unit
                            font.letterSpacing: 1 * frame.unit
                        }
                        Text {
                            objectName: "aboutVersion"
                            Layout.fillWidth: true
                            text: qsTr("Version %1 · build %2").arg(root.info.version).arg(root.info.buildNumber)
                            elide: Text.ElideRight
                            color: Theme.ink
                            font.family: Theme.bodyFont
                            font.pixelSize: 18 * frame.unit

                            TapHandler {
                                onTapped: root.versionTaps += 1
                            }
                        }
                        // Text only: a mail link would leave the game, and then it would need the parental gate.
                        Text {
                            objectName: "aboutSupport"
                            Layout.fillWidth: true
                            text: "support@iainchesworthlabs.com"
                            textFormat: Text.PlainText
                            fontSizeMode: Text.HorizontalFit
                            minimumPixelSize: 12
                            color: Theme.ink
                            font.family: Theme.bodyFont
                            font.pixelSize: 16 * frame.unit
                        }
                    }
                }

                ComicCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: facts.implicitHeight + 28 * frame.unit + 2 * borderWidth
                    shadowOffset: Theme.shadowSmall

                    ColumnLayout {
                        id: facts

                        anchors.fill: parent
                        anchors.margins: 14 * frame.unit + 5
                        anchors.leftMargin: 18 * frame.unit + 5
                        anchors.rightMargin: 18 * frame.unit + 5
                        spacing: 4 * frame.unit

                        Repeater {
                            model: [
                                {
                                    "name": "revision",
                                    "label": qsTr("Revision"),
                                    "value": root.info.commit
                                },
                                {
                                    "name": "branch",
                                    "label": qsTr("Branch"),
                                    "value": root.info.branch
                                },
                                {
                                    "name": "built",
                                    "label": qsTr("Built"),
                                    "value": Theme.formatBuildDate(root.info.date)
                                }
                            ]

                            delegate: RowLayout {
                                id: fact

                                required property var modelData

                                Layout.fillWidth: true

                                Text {
                                    text: fact.modelData.label
                                    color: Theme.ink
                                    font.family: Theme.bodyFont
                                    font.pixelSize: 18 * frame.unit
                                }
                                Item {
                                    Layout.fillWidth: true
                                }
                                Text {
                                    objectName: fact.modelData.name + "Value"
                                    text: fact.modelData.value
                                    color: Theme.ink
                                    font.family: Theme.bodyFont
                                    font.pixelSize: 18 * frame.unit
                                }
                            }
                        }
                    }
                }

                ComicCard {
                    objectName: "fontLicences"
                    Layout.fillWidth: true
                    Layout.preferredHeight: fonts.implicitHeight + 28 * frame.unit + 2 * borderWidth
                    shadowOffset: Theme.shadowSmall

                    ColumnLayout {
                        id: fonts

                        anchors.fill: parent
                        anchors.margins: 14 * frame.unit + 5
                        anchors.leftMargin: 18 * frame.unit + 5
                        anchors.rightMargin: 18 * frame.unit + 5
                        spacing: 8 * frame.unit

                        Text {
                            text: qsTr("FONT LICENCES")
                            color: Theme.ink
                            font.family: Theme.displayFont
                            font.pixelSize: 24 * frame.unit
                            font.letterSpacing: 1 * frame.unit
                        }
                        // The names are in red, and the text says what each is, so the colour only adds to it.
                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            textFormat: Text.StyledText
                            text: qsTr("<font color=\"%1\">HBM Display</font>, from Bangers<br>© 2010 The Bangers Project Authors<br>SIL Open Font License 1.1").arg(Theme.red)
                            color: Theme.ink
                            font.family: Theme.bodyFont
                            font.pixelSize: 16 * frame.unit
                        }
                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            textFormat: Text.StyledText
                            text: qsTr("<font color=\"%1\">HBM Body</font>, from Lilita One<br>© 2011 Juan Montoreano<br>SIL Open Font License 1.1").arg(Theme.red)
                            color: Theme.ink
                            font.family: Theme.bodyFont
                            font.pixelSize: 16 * frame.unit
                        }
                    }
                }

                RowButton {
                    objectName: "licenceButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 56 * frame.unit
                    unit: frame.unit
                    label: qsTr("Licence")
                    variant: "secondary"
                    displayLabel: false
                    pixelSize: 20 * frame.unit
                    borderWidth: Theme.outlineSmall
                    radius: 16
                    shadowOffset: 5
                    horizontalPadding: 12
                    onClicked: root.openLicence()
                }

                RowButton {
                    objectName: "noticesButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 56 * frame.unit
                    unit: frame.unit
                    label: qsTr("Third-party notices")
                    variant: "secondary"
                    displayLabel: false
                    pixelSize: 20 * frame.unit
                    borderWidth: Theme.outlineSmall
                    radius: 16
                    shadowOffset: 5
                    horizontalPadding: 12
                    onClicked: root.openNotices()
                }

                RowButton {
                    objectName: "privacyButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 56 * frame.unit
                    unit: frame.unit
                    label: qsTr("Privacy policy")
                    hint: qsTr("ask an adult first")
                    variant: "secondary"
                    displayLabel: false
                    pixelSize: 20 * frame.unit
                    hintPixelSize: 16 * frame.unit
                    borderWidth: Theme.outlineSmall
                    radius: 16
                    shadowOffset: 5
                    horizontalPadding: 12
                    onClicked: root.game.requestLink(root.game.privacyPolicyUrl)
                }

                RowButton {
                    objectName: "sourceButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 56 * frame.unit
                    unit: frame.unit
                    label: qsTr("Source code")
                    hint: qsTr("ask an adult first")
                    variant: "secondary"
                    displayLabel: false
                    pixelSize: 20 * frame.unit
                    hintPixelSize: 16 * frame.unit
                    borderWidth: Theme.outlineSmall
                    radius: 16
                    shadowOffset: 5
                    horizontalPadding: 12
                    onClicked: root.game.requestLink(root.game.repositoryUrl)
                }

                RowButton {
                    objectName: "developerButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 56 * frame.unit
                    visible: root.developerShown
                    unit: frame.unit
                    label: qsTr("Developer")
                    hint: qsTr("ask an adult first")
                    variant: "secondary"
                    displayLabel: false
                    pixelSize: 20 * frame.unit
                    hintPixelSize: 16 * frame.unit
                    borderWidth: Theme.outlineSmall
                    radius: 16
                    shadowOffset: 5
                    horizontalPadding: 12
                    onClicked: root.game.requestDeveloper()
                }
            }
        }
    }

    TextViewer {
        id: viewerScreen

        objectName: "textViewer"
        anchors.fill: parent
        visible: root.viewer !== ""
        focus: false
        title: root.viewer === "licence" ? qsTr("LICENCE") : qsTr("NOTICES")
        // The notices are long, and a hidden Text still lays out its text, which made About slow to open.
        text: root.viewer === "" ? "" : root.viewer === "licence" ? root.licenceText : (root.game.noticesText !== "" ? root.game.noticesText : qsTr("This build does not contain the notices."))
        onBackClicked: root.viewer = ""
    }

    readonly property string licenceText: qsTr("Heart Boom Maths is free software. You can use it, study it, share it and change it under the terms of the GNU General Public License, version 3 or, at your option, any later version.\n\nWe share it because we think that it is useful, but it has no warranty. It does not have the implied warranty of merchantability or of fitness for a particular purpose.\n\nThe full licence is in the LICENSE file of the source code. To open the source code, tap Source code on the ABOUT screen. The fonts have their own licence, the SIL Open Font License 1.1. The other parts of the game also have their own licences. Refer to Third-party notices.")
}

// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

// The Developer page: the switch that starts the profiler Tracy, what the profiler does now, and the switch that makes the
// next launch wait for a viewer (docs/profiling.md). Five taps on the version in About show the way in, and the parental
// gate is in front of it.
ScreenFrame {
    id: root

    required property DeveloperModel developer

    readonly property bool available: root.developer.profilingAvailable
    readonly property string statusText: {
        switch (root.developer.profilingStatus) {
        case DeveloperModel.Connected:
            return qsTr("Tracy is connected.");
        case DeveloperModel.Listening:
            return root.developer.loopbackOnly ? qsTr("On. In Tracy on this computer, connect to:") : qsTr("On. In Tracy on a computer on this network, connect to:");
        case DeveloperModel.Stopping:
            return qsTr("On until the game closes. The next start is without the profiler.");
        default:
            return qsTr("Off. No program can connect to the game.");
        }
    }

    title: qsTr("DEVELOPER")
    designHeight: 640

    Timer {
        interval: 1000
        repeat: true
        running: root.visible
        triggeredOnStart: true
        onTriggered: root.developer.refresh()
    }

    component Note: Text {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        color: Theme.ink
        font.family: Theme.bodyFont
        font.pixelSize: 18 * root.unit
    }

    SettingRow {
        objectName: "profilingRow"
        Layout.fillWidth: true
        visible: root.available
        unit: root.unit
        title: qsTr("Profiler")
        hint: qsTr("Starts now and with the game")
        switchObjectName: "profilingSwitch"
        checked: root.developer.profilingOn
        onToggleRequested: root.developer.setProfilingOn(!root.developer.profilingOn)

        GearIcon {
            anchors.fill: parent
        }
    }

    SettingRow {
        objectName: "launchWaitRow"
        Layout.fillWidth: true
        visible: root.available
        unit: root.unit
        title: qsTr("Wait for Tracy")
        hint: qsTr("At the next start only, for %1 seconds").arg(root.developer.launchWaitSeconds)
        switchObjectName: "launchWaitSwitch"
        checked: root.developer.waitNextLaunch
        onToggleRequested: root.developer.setWaitNextLaunch(!root.developer.waitNextLaunch)

        PauseIcon {
            anchors.fill: parent
        }
    }

    ComicCard {
        objectName: "profilingCard"
        Layout.fillWidth: true
        Layout.preferredHeight: notes.implicitHeight + 28 * root.unit + 2 * borderWidth
        shadowOffset: Theme.shadowSmall

        ColumnLayout {
            id: notes

            anchors.fill: parent
            anchors.margins: 14 * root.unit + 5
            spacing: 10 * root.unit

            Note {
                objectName: "profilingStatus"
                text: root.available ? root.statusText : qsTr("This build has no profiler.")
                Accessible.role: Accessible.StaticText
                Accessible.name: text
            }

            Note {
                objectName: "profilerAddresses"
                visible: root.available && root.developer.profilingStatus !== DeveloperModel.Off
                text: root.developer.addresses.length > 0 ? root.developer.addresses.join("\n") : qsTr("This device is on no network.")
                font.pixelSize: 24 * root.unit
            }

            Note {
                visible: root.available
                text: qsTr("Tracy reads the times of the game and the details of this device. It does not read the names of the players, and nothing goes to the internet.")
                font.pixelSize: 16 * root.unit
            }
        }
    }

    Item {
        Layout.fillHeight: true
    }
}

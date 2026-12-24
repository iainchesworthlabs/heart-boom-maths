// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes

// One choice of a set. The picked one is blue and wears a tick on its corner, so it is marked by shape and not by colour
// alone, and a screen reader hears it as a radio button that is on.
ComicButton {
    id: root

    property bool picked: false
    property real unit: 1

    variant: picked ? "primary" : "secondary"
    borderWidth: Theme.outlineSmall
    shadowOffset: 0
    Accessible.role: Accessible.RadioButton
    Accessible.checkable: true
    Accessible.checked: picked

    Shape {
        objectName: "pickTick"
        x: root.width - width * 0.7
        y: -height * 0.3
        width: 24 * root.unit
        height: 24 * root.unit
        visible: root.picked
        preferredRendererType: Shape.CurveRenderer

        ShapePath {
            fillColor: Theme.white
            strokeColor: Theme.ink
            strokeWidth: 3 * root.unit
            scale: Qt.size(root.unit, root.unit)

            PathSvg {
                path: "M2 12 A10 10 0 1 0 22 12 A10 10 0 1 0 2 12 Z"
            }
        }
        ShapePath {
            fillColor: "transparent"
            strokeColor: Theme.ink
            strokeWidth: 3 * root.unit
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            scale: Qt.size(root.unit, root.unit)

            PathSvg {
                path: "M7 12 L10.5 15.5 L17 8.5"
            }
        }
    }
}

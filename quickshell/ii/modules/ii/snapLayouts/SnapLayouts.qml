pragma ComponentBehavior: Bound
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

Scope {
    id: root
    property bool open: false

    function runSnap(action) {
        Quickshell.execDetached(["bash", "-c", `"$HOME/.local/bin/hypr-snap.py" ${action}`]);
        root.open = false;
    }

    IpcHandler {
        target: "snapLayouts"
        function toggle(): void {
            root.open = !root.open;
        }
        function close(): void {
            root.open = false;
        }
    }

    component SnapZoneBtn: Rectangle {
        id: btn
        required property string actionName
        property string labelText: ""
        property bool accentTile: false
        radius: 6
        color: zoneMa.containsMouse
            ? (accentTile ? "#34d39966" : Appearance.colors.colPrimary)
            : (accentTile ? "#34d39922" : Appearance.colors.colLayer2)
        border.width: 1
        border.color: zoneMa.containsMouse
            ? (accentTile ? "#34d399" : Appearance.colors.colPrimary)
            : Appearance.colors.colLayer0Border

        StyledText {
            visible: btn.labelText.length > 0
            anchors.centerIn: parent
            text: btn.labelText
            font.pixelSize: 10
            font.weight: Font.Medium
            color: zoneMa.containsMouse ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
        }

        MouseArea {
            id: zoneMa
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.runSnap(btn.actionName)
        }
    }

    Loader {
        active: root.open
        sourceComponent: PanelWindow {
            id: snapWin
            anchors {
                top: true
                bottom: true
                left: true
                right: true
            }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickshell:snapLayouts"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            color: "transparent"

            Component.onCompleted: keyScope.forceActiveFocus()

            MouseArea {
                anchors.fill: parent
                onClicked: root.open = false
            }

            FocusScope {
                id: keyScope
                anchors.fill: parent
                focus: true
                Keys.onEscapePressed: root.open = false
                Keys.onPressed: event => {
                    const map = {
                        [Qt.Key_1]: "left",
                        [Qt.Key_2]: "right",
                        [Qt.Key_3]: "left-70",
                        [Qt.Key_4]: "right-30",
                        [Qt.Key_5]: "left-30",
                        [Qt.Key_6]: "right-70",
                        [Qt.Key_7]: "third-left",
                        [Qt.Key_8]: "third-center",
                        [Qt.Key_9]: "third-right",
                        [Qt.Key_T]: "tile-all",
                        [Qt.Key_C]: "center",
                        [Qt.Key_M]: "maximize"
                    };
                    if (map[event.key]) {
                        root.runSnap(map[event.key]);
                        event.accepted = true;
                    }
                }
            }

            Rectangle {
                anchors.centerIn: parent
                width: 740
                height: 280
                radius: Appearance.rounding.large
                color: Appearance.colors.colLayer0
                border.width: 1
                border.color: Appearance.colors.colLayer0Border

                MouseArea {
                    anchors.fill: parent
                    onClicked: {}
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14

                    RowLayout {
                        Layout.fillWidth: true
                        StyledText {
                            Layout.fillWidth: true
                            text: Translation.tr("Snap Layouts — Window Placement")
                            font.pixelSize: Appearance.font.pixelSize.normal
                            font.weight: Font.DemiBold
                            color: Appearance.colors.colOnLayer0
                        }
                        StyledText {
                            text: Translation.tr("Esc to close • Keys 1–9, T, C, M")
                            font.pixelSize: Appearance.font.pixelSize.smaller
                            color: Appearance.colors.colSubtext
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 10

                        // 1. 50 / 50
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: Appearance.rounding.normal
                            color: Appearance.colors.colLayer1
                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                spacing: 5
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "left"; labelText: "50% [1]" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "right"; labelText: "50% [2]" }
                            }
                        }

                        // 2. 70 / 30
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: Appearance.rounding.normal
                            color: Appearance.colors.colLayer1
                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                spacing: 5
                                SnapZoneBtn { Layout.fillWidth: true; Layout.preferredWidth: 7; Layout.fillHeight: true; actionName: "left-70"; labelText: "70% [3]" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.preferredWidth: 3; Layout.fillHeight: true; actionName: "right-30"; labelText: "[4]" }
                            }
                        }

                        // 3. 30 / 70
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: Appearance.rounding.normal
                            color: Appearance.colors.colLayer1
                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                spacing: 5
                                SnapZoneBtn { Layout.fillWidth: true; Layout.preferredWidth: 3; Layout.fillHeight: true; actionName: "left-30"; labelText: "[5]" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.preferredWidth: 7; Layout.fillHeight: true; actionName: "right-70"; labelText: "70% [6]" }
                            }
                        }

                        // 4. 3 Columns
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: Appearance.rounding.normal
                            color: Appearance.colors.colLayer1
                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                spacing: 4
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "third-left"; labelText: "7" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "third-center"; labelText: "8" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "third-right"; labelText: "9" }
                            }
                        }

                        // 5. 4 Quadrants
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: Appearance.rounding.normal
                            color: Appearance.colors.colLayer1
                            GridLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                columns: 2
                                rowSpacing: 5
                                columnSpacing: 5
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "top-left" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "top-right" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "bottom-left" }
                                SnapZoneBtn { Layout.fillWidth: true; Layout.fillHeight: true; actionName: "bottom-right" }
                            }
                        }
                    }

                    // Hybrid / Tiling quick row
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        SnapZoneBtn { Layout.fillWidth: true; implicitHeight: 38; actionName: "tile-left"; labelText: "⊞ " + Translation.tr("Tile Left"); accentTile: true }
                        SnapZoneBtn { Layout.fillWidth: true; implicitHeight: 38; actionName: "tile-right"; labelText: "⊞ " + Translation.tr("Tile Right"); accentTile: true }
                        SnapZoneBtn { Layout.fillWidth: true; implicitHeight: 38; actionName: "tile-all"; labelText: "⊞ " + Translation.tr("Tile All") + " [T]"; accentTile: true }
                        SnapZoneBtn { Layout.fillWidth: true; implicitHeight: 38; actionName: "center"; labelText: "◻ " + Translation.tr("Center") + " [C]" }
                        SnapZoneBtn { Layout.fillWidth: true; implicitHeight: 38; actionName: "maximize"; labelText: "⛶ " + Translation.tr("Maximize") + " [M]" }
                    }
                }
            }
        }
    }
}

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
import Quickshell.Widgets

Scope {
    id: root
    property bool open: false

    IpcHandler {
        target: "appShelf"
        function toggle(): void {
            root.open = !root.open;
        }
        function close(): void {
            root.open = false;
        }
    }

    Loader {
        active: root.open
        sourceComponent: PanelWindow {
            id: shelfWin
            anchors {
                top: true
                bottom: true
                left: true
                right: true
            }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickshell:appShelf"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            color: "transparent"

            property string searchText: ""
            readonly property var filteredApps: {
                const q = searchText.trim().toLowerCase();
                const all = DesktopEntries.applications.values
                    .filter(app => app && !app.noDisplay)
                    .sort((a, b) => (a.name || "").localeCompare(b.name || ""));
                if (!q) return all;
                return all.filter(app => {
                    const hay = [
                        app.name || "",
                        app.genericName || "",
                        app.comment || "",
                        app.id || "",
                        (app.keywords || []).join(" ")
                    ].join(" ").toLowerCase();
                    return hay.includes(q);
                });
            }

            Component.onCompleted: searchInput.forceActiveFocus()

            // Click outside card to close
            MouseArea {
                anchors.fill: parent
                onClicked: root.open = false
            }

            Rectangle {
                id: card
                anchors.centerIn: parent
                width: Math.min(880, parent.width - 80)
                height: Math.min(600, parent.height - 100)
                radius: Appearance.rounding.large
                color: Appearance.colors.colLayer0
                border.width: 1
                border.color: Appearance.colors.colLayer0Border

                // Eat clicks inside card so backdrop doesn't close it
                MouseArea {
                    anchors.fill: parent
                    onClicked: {}
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14

                    // Search bar
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 42
                        radius: Appearance.rounding.normal
                        color: Appearance.colors.colLayer1
                        border.width: 1
                        border.color: searchInput.activeFocus ? Appearance.colors.colPrimary : Appearance.colors.colLayer0Border

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 10
                            spacing: 8

                            MaterialSymbol {
                                text: "search"
                                iconSize: Appearance.font.pixelSize.larger
                                color: Appearance.colors.colOnLayer1
                            }

                            TextInput {
                                id: searchInput
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignVCenter
                                color: Appearance.colors.colOnLayer0
                                selectionColor: Appearance.colors.colPrimary
                                font.family: Appearance.font.family.main
                                font.pixelSize: Appearance.font.pixelSize.normal
                                clip: true
                                onTextChanged: shelfWin.searchText = text
                                Keys.onEscapePressed: root.open = false
                                Keys.onReturnPressed: {
                                    if (shelfWin.filteredApps.length > 0) {
                                        shelfWin.filteredApps[0].execute();
                                        root.open = false;
                                    }
                                }

                                StyledText {
                                    anchors.verticalCenter: parent.verticalCenter
                                    visible: searchInput.text.length === 0
                                    text: Translation.tr("Search apps (Right-click to pin to dock)...")
                                    color: Appearance.colors.colSubtext
                                    font.pixelSize: Appearance.font.pixelSize.small
                                }
                            }

                            RippleButton {
                                visible: searchInput.text.length > 0
                                implicitWidth: 26
                                implicitHeight: 26
                                buttonRadius: Appearance.rounding.full
                                colBackground: "transparent"
                                onClicked: {
                                    searchInput.text = "";
                                    searchInput.forceActiveFocus();
                                }
                                contentItem: MaterialSymbol {
                                    anchors.centerIn: parent
                                    text: "close"
                                    iconSize: Appearance.font.pixelSize.normal
                                    color: Appearance.colors.colOnLayer1
                                }
                            }

                            StyledText {
                                text: `${shelfWin.filteredApps.length}`
                                color: Appearance.colors.colSubtext
                                font.pixelSize: Appearance.font.pixelSize.smaller
                            }
                        }
                    }

                    // True 2D scrollable App Grid
                    GridView {
                        id: grid
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        flow: GridView.FlowLeftToRight
                        boundsBehavior: Flickable.StopAtBounds
                        readonly property int cols: 6
                        cellWidth: Math.floor(width / cols)
                        cellHeight: 112
                        model: shelfWin.filteredApps

                        ScrollBar.vertical: ScrollBar {
                            policy: ScrollBar.AsNeeded
                        }

                        delegate: Item {
                            id: cell
                            required property var modelData
                            width: grid.cellWidth
                            height: grid.cellHeight

                            readonly property bool pinned: TaskbarApps.isPinned(modelData.id)

                            RippleButton {
                                anchors.fill: parent
                                anchors.margins: 4
                                buttonRadius: Appearance.rounding.normal
                                colBackground: "transparent"
                                colBackgroundHover: Appearance.colors.colLayer1Hover
                                colRipple: Appearance.colors.colLayer1Active

                                onClicked: {
                                    cell.modelData.execute();
                                    root.open = false;
                                }
                                altAction: () => {
                                    TaskbarApps.togglePin(cell.modelData.id);
                                }

                                contentItem: Item {
                                    anchors.fill: parent

                                    MaterialSymbol {
                                        visible: cell.pinned
                                        anchors.top: parent.top
                                        anchors.right: parent.right
                                        anchors.margins: 4
                                        text: "keep"
                                        iconSize: 13
                                        color: Appearance.colors.colPrimary
                                    }

                                    ColumnLayout {
                                        anchors.fill: parent
                                        anchors.margins: 6
                                        spacing: 6

                                        IconImage {
                                            Layout.alignment: Qt.AlignHCenter
                                            source: Quickshell.iconPath(cell.modelData.icon, "application-x-executable")
                                            implicitSize: 48
                                        }

                                        StyledText {
                                            Layout.fillWidth: true
                                            Layout.alignment: Qt.AlignHCenter
                                            text: cell.modelData.name || cell.modelData.id
                                            horizontalAlignment: Text.AlignHCenter
                                            elide: Text.ElideRight
                                            wrapMode: Text.Wrap
                                            maximumLineCount: 2
                                            font.pixelSize: Appearance.font.pixelSize.smaller
                                            color: Appearance.colors.colOnLayer0
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

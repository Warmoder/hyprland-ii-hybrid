pragma ComponentBehavior: Bound
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import Qt5Compat.GraphicalEffects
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
    property int selectedIndex: 0
    property string filterText: ""
    property var windowsModel: []

    function rebuildModel(stepDelta) {
        const q = filterText.trim().toLowerCase();
        const list = [];
        for (const t of ToplevelManager.toplevels.values) {
            if (!t) continue;
            if (q.length > 0) {
                const hay = ((t.title || "") + " " + (t.appId || "")).toLowerCase();
                if (!hay.includes(q)) continue;
            }
            list.push(t);
        }
        windowsModel = list;
        if (list.length === 0) {
            if (q.length === 0) open = false;
            selectedIndex = 0;
            return;
        }
        if (!open) {
            open = true;
            selectedIndex = list.length > 1 ? (stepDelta > 0 ? 1 : list.length - 1) : 0;
        } else {
            selectedIndex = (selectedIndex + stepDelta + list.length) % list.length;
        }
    }

    function activateSelected() {
        if (selectedIndex >= 0 && selectedIndex < windowsModel.length) {
            windowsModel[selectedIndex]?.activate();
        }
        filterText = "";
        open = false;
    }

    function closeSelected() {
        if (selectedIndex >= 0 && selectedIndex < windowsModel.length) {
            windowsModel[selectedIndex]?.close();
            refreshAfterClose.restart();
        }
    }

    Timer {
        id: refreshAfterClose
        interval: 140
        onTriggered: root.rebuildModel(0)
    }

    IpcHandler {
        target: "altTab"
        function next(): void {
            if (!root.open) root.filterText = "";
            root.rebuildModel(1);
        }
        function prev(): void {
            if (!root.open) root.filterText = "";
            root.rebuildModel(-1);
        }
        function close(): void {
            root.filterText = "";
            root.open = false;
        }
    }

    Loader {
        active: root.open
        sourceComponent: PanelWindow {
            id: win
            anchors {
                top: true
                bottom: true
                left: true
                right: true
            }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickshell:altTab"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            color: "transparent"

            Component.onCompleted: focusCatcher.forceActiveFocus()

            MouseArea {
                anchors.fill: parent
                onClicked: {
                    root.filterText = "";
                    root.open = false;
                }
            }

            FocusScope {
                id: focusCatcher
                anchors.fill: parent
                focus: true

                Keys.onEscapePressed: {
                    if (root.filterText.length > 0) {
                        root.filterText = "";
                        root.rebuildModel(0);
                    } else {
                        root.open = false;
                    }
                }
                Keys.onReturnPressed: root.activateSelected()
                Keys.onSpacePressed: root.activateSelected()
                Keys.onTabPressed: root.rebuildModel(1)
                Keys.onBacktabPressed: root.rebuildModel(-1)
                Keys.onRightPressed: root.rebuildModel(1)
                Keys.onLeftPressed: root.rebuildModel(-1)
                Keys.onDeletePressed: root.closeSelected()
                Keys.onPressed: event => {
                    if (event.key === Qt.Key_Backspace) {
                        if (root.filterText.length > 0) {
                            root.filterText = root.filterText.slice(0, -1);
                            root.rebuildModel(0);
                            event.accepted = true;
                        }
                    } else if (event.text && event.text.length === 1 && !event.modifiers && event.key !== Qt.Key_Tab && event.key !== Qt.Key_Return && event.key !== Qt.Key_Escape && event.key !== Qt.Key_Space && event.key !== Qt.Key_Delete) {
                        root.filterText += event.text;
                        root.rebuildModel(0);
                        event.accepted = true;
                    }
                }
            }

            Rectangle {
                id: card
                anchors.centerIn: parent
                width: Math.min(parent.width - 80, Math.max(420, listView.contentWidth + 32))
                height: 306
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
                    anchors.margins: 14
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        StyledText {
                            Layout.fillWidth: true
                            text: root.filterText.length > 0
                                ? `🔍 ${root.filterText}`
                                : Translation.tr("Type to filter • Middle-click or Del to close")
                            font.pixelSize: Appearance.font.pixelSize.smaller
                            color: root.filterText.length > 0 ? Appearance.colors.colPrimary : Appearance.colors.colSubtext
                        }
                    }

                    ListView {
                        id: listView
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        orientation: ListView.Horizontal
                        spacing: 12
                        clip: true
                        model: root.windowsModel
                        currentIndex: root.selectedIndex

                        onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)

                        delegate: Rectangle {
                            id: itemCard
                            required property var modelData
                            required property int index
                            readonly property bool isSelected: index === root.selectedIndex
                            readonly property var clientInfo: HyprlandData.clientForToplevel(modelData)
                            readonly property bool isMinimized: (clientInfo?.workspace?.name ?? "") === "special:minimized"
                            readonly property string wsBadge: isMinimized
                                ? Translation.tr("Min")
                                : ("WS " + (clientInfo?.workspace?.name ?? "?"))

                            width: 240
                            height: listView.height
                            radius: Appearance.rounding.normal
                            color: isSelected ? Appearance.colors.colSecondaryContainer : Appearance.colors.colLayer1
                            border.width: isSelected ? 2 : 1
                            border.color: isSelected ? Appearance.colors.colPrimary : Appearance.colors.colLayer0Border

                            MouseArea {
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                                onEntered: root.selectedIndex = itemCard.index
                                onClicked: mouse => {
                                    root.selectedIndex = itemCard.index;
                                    if (mouse.button === Qt.MiddleButton) {
                                        root.closeSelected();
                                    } else {
                                        root.activateSelected();
                                    }
                                }
                            }

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 8

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8

                                    IconImage {
                                        source: Quickshell.iconPath(AppSearch.guessIcon(itemCard.modelData?.appId ?? ""), "application-x-executable")
                                        implicitSize: 20
                                    }

                                    StyledText {
                                        Layout.fillWidth: true
                                        text: itemCard.modelData?.title || itemCard.modelData?.appId || Translation.tr("Window")
                                        elide: Text.ElideRight
                                        font.pixelSize: Appearance.font.pixelSize.small
                                        font.weight: Font.Medium
                                        color: Appearance.colors.colOnLayer0
                                    }

                                    Rectangle {
                                        radius: Appearance.rounding.full
                                        color: itemCard.isMinimized ? Appearance.colors.colPrimary : Appearance.colors.colLayer2
                                        implicitWidth: wsTxt.implicitWidth + 10
                                        implicitHeight: 18
                                        StyledText {
                                            id: wsTxt
                                            anchors.centerIn: parent
                                            text: itemCard.wsBadge
                                            font.pixelSize: 10
                                            color: itemCard.isMinimized ? Appearance.m3colors.m3onPrimary : Appearance.colors.colSubtext
                                        }
                                    }
                                }

                                Item {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true

                                    ScreencopyView {
                                        id: preview
                                        anchors.centerIn: parent
                                        captureSource: itemCard.modelData
                                        live: true
                                        paintCursor: false
                                        constraintSize: Qt.size(216, 175)
                                        layer.enabled: true
                                        layer.effect: OpacityMask {
                                            maskSource: Rectangle {
                                                width: preview.width
                                                height: preview.height
                                                radius: Appearance.rounding.small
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
}

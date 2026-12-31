pragma ComponentBehavior: Bound
import Qt5Compat.GraphicalEffects
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets
import Quickshell.Wayland
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.common.functions

Item {
    id: root
    property real maxWindowPreviewHeight: 200
    property real maxWindowPreviewWidth: 300
    property real windowControlsHeight: 30
    property real buttonPadding: 5

    property Item lastHoveredButton: null
    property bool buttonHovered: false
    property bool requestDockShow: previewPopup.show || contextMenuPopup.show

    Layout.fillHeight: true
    Layout.topMargin: Appearance.sizes.hyprlandGapsOut
    implicitWidth: listView.implicitWidth

    function popupCenterXForButton(button) {
        if (!button || !root.QsWindow)
            return 0;
        return root.QsWindow.mapFromItem(button, button.width / 2, 0).x;
    }

    function openContextMenu(button) {
        if (!button || !button.appToplevel) return;
        if (contextMenuPopup.show && contextMenuPopup.targetAppId === button.appToplevel.appId) {
            contextMenuPopup.close();
            return;
        }
        contextMenuPopup.openFor(button);
    }

    StyledListView {
        id: listView
        spacing: 2
        orientation: ListView.Horizontal
        anchors {
            top: parent.top
            bottom: parent.bottom
        }
        implicitWidth: contentWidth

        Behavior on implicitWidth {
            animation: Appearance.animation.elementMoveFast.numberAnimation.createObject(this)
        }

        model: ScriptModel {
            objectProp: "appId"
            values: TaskbarApps.apps
        }
        delegate: DockAppButton {
            required property var modelData
            appToplevel: modelData
            appListRoot: root

            topInset: Appearance.sizes.hyprlandGapsOut + root.buttonPadding
            bottomInset: Appearance.sizes.hyprlandGapsOut + root.buttonPadding
        }
    }

    PopupWindow {
        id: previewPopup
        property var appTopLevel: root.lastHoveredButton?.appToplevel

        property bool shouldShow: !contextMenuPopup.show && (popupMouseArea.containsMouse || root.buttonHovered) && appTopLevel && appTopLevel.toplevels && appTopLevel.toplevels.length > 0

        property bool show: false
        property real cachedCenterX: 0

        Connections {
            target: root
            function onLastHoveredButtonChanged() {
                if (root.lastHoveredButton && root.QsWindow)
                    previewPopup.cachedCenterX = root.popupCenterXForButton(root.lastHoveredButton);
            }
            function onButtonHoveredChanged() {
                if (root.buttonHovered && root.lastHoveredButton && root.QsWindow)
                    previewPopup.cachedCenterX = root.popupCenterXForButton(root.lastHoveredButton);
                updateTimer.restart();
            }
        }

        onShouldShowChanged: {
            updateTimer.restart();
        }

        Timer {
            id: updateTimer
            interval: 100
            onTriggered: {
                previewPopup.show = previewPopup.shouldShow;
            }
        }

        anchor {
            window: root.QsWindow.window
            adjustment: PopupAdjustment.None
            gravity: Edges.Top | Edges.Right
            edges: Edges.Top | Edges.Left
        }

        visible: popupBackground.opacity > 0
        color: "transparent"
        implicitWidth: root.QsWindow.window?.width ?? 1
        implicitHeight: popupMouseArea.implicitHeight + root.windowControlsHeight + Appearance.sizes.elevationMargin * 2

        MouseArea {
            id: popupMouseArea
            anchors.bottom: parent.bottom
            implicitWidth: popupBackground.implicitWidth + Appearance.sizes.elevationMargin * 2
            implicitHeight: root.maxWindowPreviewHeight + root.windowControlsHeight + Appearance.sizes.elevationMargin * 2
            hoverEnabled: true
            x: previewPopup.cachedCenterX - width / 2

            StyledRectangularShadow {
                target: popupBackground
                opacity: previewPopup.show ? 1 : 0
                visible: opacity > 0
                Behavior on opacity {
                    animation: Appearance.animation.elementMoveFast.numberAnimation.createObject(this)
                }
            }

            Rectangle {
                id: popupBackground
                property real padding: 5
                opacity: previewPopup.show ? 1 : 0
                visible: opacity > 0
                Behavior on opacity {
                    animation: Appearance.animation.elementMoveFast.numberAnimation.createObject(this)
                }
                clip: true
                color: Appearance.colors.colLayer0
                radius: Appearance.rounding.normal
                anchors.bottom: parent.bottom
                anchors.bottomMargin: Appearance.sizes.elevationMargin
                anchors.horizontalCenter: parent.horizontalCenter
                implicitHeight: previewRowLayout.implicitHeight + padding * 2
                implicitWidth: previewRowLayout.implicitWidth + padding * 2
                Behavior on implicitWidth {
                    animation: Appearance.animation.elementMoveFast.numberAnimation.createObject(this)
                }
                Behavior on implicitHeight {
                    animation: Appearance.animation.elementMoveFast.numberAnimation.createObject(this)
                }

                RowLayout {
                    id: previewRowLayout
                    anchors.centerIn: parent
                    Repeater {
                        model: ScriptModel {
                            values: previewPopup.appTopLevel?.toplevels ?? []
                        }
                        RippleButton {
                            id: windowButton
                            Layout.fillHeight: true
                            required property var modelData
                            padding: 0
                            middleClickAction: () => {
                                windowButton.modelData?.close();
                            }
                            onClicked: {
                                windowButton.modelData?.activate();
                            }
                            contentItem: ColumnLayout {
                                implicitWidth: screencopyView.implicitWidth
                                implicitHeight: screencopyView.implicitHeight

                                ButtonGroup {
                                    contentWidth: parent.width - anchors.margins * 2
                                    StyledText {
                                        Layout.margins: 5
                                        Layout.fillWidth: true
                                        font.pixelSize: Appearance.font.pixelSize.small
                                        text: windowButton.modelData?.title
                                        elide: Text.ElideRight
                                        color: Appearance.m3colors.m3onSurface
                                    }
                                    GroupButton {
                                        id: closeButton
                                        colBackground: ColorUtils.transparentize(Appearance.colors.colSurfaceContainer)
                                        baseWidth: root.windowControlsHeight
                                        baseHeight: root.windowControlsHeight
                                        buttonRadius: Appearance.rounding.full
                                        contentItem: MaterialSymbol {
                                            anchors.centerIn: parent
                                            horizontalAlignment: Text.AlignHCenter
                                            text: "close"
                                            iconSize: Appearance.font.pixelSize.normal
                                            color: Appearance.m3colors.m3onSurface
                                        }
                                        onClicked: {
                                            windowButton.modelData?.close();
                                        }
                                    }
                                }
                                Item {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    implicitHeight: screencopyView.height
                                    implicitWidth: screencopyView.width
                                    ScreencopyView {
                                        id: screencopyView
                                        anchors.centerIn: parent
                                        captureSource: windowButton.modelData
                                        live: true
                                        paintCursor: true
                                        constraintSize: Qt.size(root.maxWindowPreviewWidth, root.maxWindowPreviewHeight)
                                        layer.enabled: true
                                        layer.effect: OpacityMask {
                                            maskSource: Rectangle {
                                                width: screencopyView.width
                                                height: screencopyView.height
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

    PopupWindow {
        id: contextMenuPopup
        property bool show: false
        property string targetAppId: ""
        property var targetEntry: null
        property var targetToplevels: []
        property real cachedCenterX: 0

        readonly property int pinIdx: TaskbarApps.findPinIndex(targetAppId)
        readonly property bool isPinned: pinIdx !== -1
        readonly property int pinCount: Config.options?.dock.pinnedApps.length ?? 0

        function openFor(button) {
            targetAppId = button.appToplevel.appId;
            targetEntry = button.desktopEntry;
            targetToplevels = button.appToplevel.toplevels ?? [];
            cachedCenterX = root.popupCenterXForButton(button);
            previewPopup.show = false;
            show = true;
            GlobalFocusGrab.addDismissable(contextMenuPopup);
        }

        function close() {
            if (!show) return;
            show = false;
            GlobalFocusGrab.removeDismissable(contextMenuPopup);
        }

        function runAction(actionId) {
            if (actionId === "launch") {
                targetEntry?.execute();
            } else if (actionId === "pin") {
                TaskbarApps.togglePin(targetAppId);
            } else if (actionId === "left") {
                TaskbarApps.movePin(targetAppId, -1);
            } else if (actionId === "right") {
                TaskbarApps.movePin(targetAppId, 1);
            } else if (actionId === "minimize") {
                const saveCmds = [];
                const moveCmds = [];
                for (const tl of targetToplevels) {
                    const addr = tl?.HyprlandToplevel?.address;
                    if (addr) {
                        saveCmds.push(`"$HOME/.local/bin/hypr-tile-memory.py" save 0x${addr} >/dev/null 2>&1 || true`);
                        moveCmds.push(`dispatch hl.dsp.window.move({ workspace = "special:minimized", follow = false, window = "address:0x${addr}" })`);
                    }
                }
                if (moveCmds.length > 0) {
                    const batch = moveCmds.join(" ; ").replace(/'/g, "'\\''");
                    Quickshell.execDetached(["bash", "-c", `${saveCmds.join(" ; ")} ; hyprctl --batch '${batch}'`]);
                }
            } else if (actionId === "close") {
                for (const tl of targetToplevels) {
                    tl?.close();
                }
            }
            close();
        }

        Connections {
            target: GlobalFocusGrab
            function onDismissed() {
                contextMenuPopup.close();
            }
        }

        anchor {
            window: root.QsWindow.window
            adjustment: PopupAdjustment.None
            gravity: Edges.Top | Edges.Right
            edges: Edges.Top | Edges.Left
        }

        visible: show
        color: "transparent"
        implicitWidth: root.QsWindow.window?.width ?? 1
        implicitHeight: menuBg.implicitHeight + Appearance.sizes.elevationMargin * 2

        Item {
            id: menuContainer
            anchors.bottom: parent.bottom
            implicitWidth: menuBg.implicitWidth + Appearance.sizes.elevationMargin * 2
            implicitHeight: menuBg.implicitHeight + Appearance.sizes.elevationMargin * 2
            x: Math.max(0, Math.min((parent.width - width), contextMenuPopup.cachedCenterX - width / 2))

            StyledRectangularShadow {
                target: menuBg
            }

            Rectangle {
                id: menuBg
                anchors.bottom: parent.bottom
                anchors.bottomMargin: Appearance.sizes.elevationMargin
                anchors.horizontalCenter: parent.horizontalCenter
                color: Appearance.colors.colLayer0
                border.width: 1
                border.color: Appearance.colors.colLayer0Border
                radius: Appearance.rounding.normal
                implicitWidth: Math.max(200, menuCol.implicitWidth + 12)
                implicitHeight: menuCol.implicitHeight + 12

                ColumnLayout {
                    id: menuCol
                    anchors.fill: parent
                    anchors.margins: 6
                    spacing: 2

                    Repeater {
                        model: [
                            {
                                id: "launch",
                                shown: contextMenuPopup.targetEntry !== null && contextMenuPopup.targetEntry !== undefined,
                                icon: "open_in_new",
                                label: Translation.tr("New window")
                            },
                            {
                                id: "minimize",
                                shown: contextMenuPopup.targetToplevels.length > 0,
                                icon: "minimize",
                                label: Translation.tr("Minimize")
                            },
                            {
                                id: "pin",
                                shown: true,
                                icon: contextMenuPopup.isPinned ? "keep_off" : "keep",
                                label: contextMenuPopup.isPinned ? Translation.tr("Unpin from dock") : Translation.tr("Pin to dock")
                            },
                            {
                                id: "left",
                                shown: contextMenuPopup.isPinned && contextMenuPopup.pinIdx > 0,
                                icon: "arrow_back",
                                label: Translation.tr("Move left")
                            },
                            {
                                id: "right",
                                shown: contextMenuPopup.isPinned && contextMenuPopup.pinIdx >= 0 && contextMenuPopup.pinIdx < contextMenuPopup.pinCount - 1,
                                icon: "arrow_forward",
                                label: Translation.tr("Move right")
                            },
                            {
                                id: "close",
                                shown: contextMenuPopup.targetToplevels.length > 0,
                                icon: "close",
                                label: contextMenuPopup.targetToplevels.length > 1 ? Translation.tr("Close all windows") : Translation.tr("Close window")
                            }
                        ]
                        delegate: RippleButton {
                            id: actBtn
                            required property var modelData
                            visible: modelData.shown
                            Layout.fillWidth: true
                            implicitHeight: 34
                            implicitWidth: actRow.implicitWidth + 24
                            buttonRadius: Appearance.rounding.small
                            colBackground: "transparent"
                            colBackgroundHover: Appearance.colors.colLayer2Hover
                            colRipple: Appearance.colors.colLayer2Active
                            onClicked: contextMenuPopup.runAction(modelData.id)
                            contentItem: RowLayout {
                                id: actRow
                                spacing: 10
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.left: parent.left
                                anchors.leftMargin: 10
                                MaterialSymbol {
                                    text: actBtn.modelData.icon
                                    iconSize: Appearance.font.pixelSize.large
                                    color: Appearance.colors.colOnLayer1
                                }
                                StyledText {
                                    text: actBtn.modelData.label
                                    font.pixelSize: Appearance.font.pixelSize.small
                                    color: Appearance.colors.colOnLayer1
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

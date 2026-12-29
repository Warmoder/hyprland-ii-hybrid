pragma ComponentBehavior: Bound
import qs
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
    property var desktopItems: []

    function refresh() {
        listProc.running = true;
    }

    Component.onCompleted: refresh()

    Timer {
        interval: 10000
        running: true
        repeat: true
        onTriggered: root.refresh()
    }

    Process {
        id: listProc
        command: [
            "python3", "-c",
            "import json, configparser\n" +
            "from pathlib import Path\n" +
            "d = Path.home() / 'Desktop'\n" +
            "d.mkdir(exist_ok=True)\n" +
            "items = []\n" +
            "for p in sorted(d.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):\n" +
            "  if p.name.startswith('.'): continue\n" +
            "  disp = p.name\n" +
            "  icon = 'folder' if p.is_dir() else 'text-x-generic'\n" +
            "  if p.suffix == '.desktop':\n" +
            "    icon = 'application-x-executable'\n" +
            "    cp = configparser.ConfigParser(interpolation=None)\n" +
            "    try:\n" +
            "      cp.read(p, encoding='utf-8')\n" +
            "      if cp.has_section('Desktop Entry'):\n" +
            "        disp = cp.get('Desktop Entry', 'Name[uk]', fallback=cp.get('Desktop Entry', 'Name', fallback=p.name))\n" +
            "        icon = cp.get('Desktop Entry', 'Icon', fallback=icon)\n" +
            "    except Exception: pass\n" +
            "  items.append({'name': p.name, 'displayName': disp, 'path': str(p), 'isDir': p.is_dir(), 'isDesktop': p.suffix == '.desktop', 'icon': icon})\n" +
            "print(json.dumps(items))"
        ]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.desktopItems = JSON.parse(text);
                } catch (e) {
                    root.desktopItems = [];
                }
            }
        }
    }

    Variants {
        model: Quickshell.screens

        PanelWindow {
            id: deskWin
            required property var modelData
            screen: modelData
            visible: !GlobalStates.screenLocked

            anchors {
                top: true
                bottom: true
                left: true
                right: true
            }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickshell:desktop"
            WlrLayershell.layer: WlrLayer.Bottom
            WlrLayershell.keyboardFocus: deskWin.renameOpen ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
            color: "transparent"

            property int selectedIndex: -1
            property bool menuOpen: false
            property real menuX: 0
            property real menuY: 0
            property var contextItem: null
            property bool renameOpen: false
            property var renameTarget: null

            function openItem(item) {
                if (!item) return;
                if (item.isDesktop) {
                    const base = item.name.replace(/\.desktop$/, "");
                    Quickshell.execDetached(["gtk-launch", base]);
                } else {
                    Quickshell.execDetached(["xdg-open", item.path]);
                }
            }

            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: mouse => {
                    if (mouse.button === Qt.RightButton) {
                        deskWin.contextItem = null;
                        deskWin.menuX = Math.min(mouse.x, deskWin.width - 235);
                        deskWin.menuY = Math.min(mouse.y, deskWin.height - 290);
                        deskWin.menuOpen = true;
                    } else {
                        deskWin.selectedIndex = -1;
                        deskWin.menuOpen = false;
                    }
                }
            }

            GridView {
                id: iconGrid
                anchors {
                    fill: parent
                    topMargin: 46
                    bottomMargin: 84
                    leftMargin: 14
                    rightMargin: 14
                }
                flow: GridView.FlowTopToBottom
                cellWidth: 96
                cellHeight: 102
                clip: true
                model: root.desktopItems

                delegate: Item {
                    id: tile
                    required property var modelData
                    required property int index
                    readonly property bool selected: deskWin.selectedIndex === index
                    width: iconGrid.cellWidth
                    height: iconGrid.cellHeight

                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 4
                        radius: Appearance.rounding.normal
                        color: tile.selected
                            ? ColorUtils.transparentize(Appearance.colors.colPrimary, 0.72)
                            : (tileMa.containsMouse ? ColorUtils.transparentize(Appearance.colors.colLayer1, 0.55) : "transparent")
                        border.width: tile.selected ? 1 : 0
                        border.color: Appearance.colors.colPrimary
                    }

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 8
                        spacing: 5

                        IconImage {
                            Layout.alignment: Qt.AlignHCenter
                            source: Quickshell.iconPath(tile.modelData.icon, "text-x-generic")
                            implicitSize: 42
                        }

                        StyledText {
                            Layout.fillWidth: true
                            Layout.alignment: Qt.AlignHCenter
                            horizontalAlignment: Text.AlignHCenter
                            text: tile.modelData.displayName || tile.modelData.name
                            font.pixelSize: 11
                            color: "#ffffff"
                            style: Text.Outline
                            styleColor: "#aa000000"
                            maximumLineCount: 2
                            wrapMode: Text.WrapAnywhere
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        id: tileMa
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: mouse => {
                            deskWin.menuOpen = false;
                            deskWin.selectedIndex = tile.index;
                            if (mouse.button === Qt.RightButton) {
                                deskWin.contextItem = tile.modelData;
                                const pt = tile.mapToItem(deskWin.contentItem, mouse.x, mouse.y);
                                deskWin.menuX = Math.min(pt.x, deskWin.width - 235);
                                deskWin.menuY = Math.min(pt.y, deskWin.height - 290);
                                deskWin.menuOpen = true;
                            }
                        }
                        onDoubleClicked: deskWin.openItem(tile.modelData)
                    }
                }
            }

            // Desktop / Icon Right-Click Context Menu
            Rectangle {
                visible: deskWin.menuOpen
                x: deskWin.menuX
                y: deskWin.menuY
                width: 225
                height: menuCol.implicitHeight + 12
                radius: Appearance.rounding.normal
                color: Appearance.colors.colLayer0
                border.width: 1
                border.color: Appearance.colors.colLayer0Border

                component MenuItemRow: RippleButton {
                    required property string iconName
                    required property string labelText
                    property var onTriggered: () => {}
                    Layout.fillWidth: true
                    implicitHeight: 34
                    buttonRadius: Appearance.rounding.small
                    colBackground: "transparent"
                    onClicked: {
                        deskWin.menuOpen = false;
                        onTriggered();
                    }
                    contentItem: RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        spacing: 10
                        MaterialSymbol {
                            text: iconName
                            iconSize: 18
                            color: Appearance.colors.colOnLayer0
                        }
                        StyledText {
                            Layout.fillWidth: true
                            text: labelText
                            font.pixelSize: Appearance.font.pixelSize.small
                            color: Appearance.colors.colOnLayer0
                        }
                    }
                }

                ColumnLayout {
                    id: menuCol
                    anchors {
                        left: parent.left
                        right: parent.right
                        top: parent.top
                        margins: 6
                    }
                    spacing: 2

                    // Icon actions
                    MenuItemRow {
                        visible: deskWin.contextItem !== null
                        iconName: "open_in_new"
                        labelText: Translation.tr("Open")
                        onTriggered: () => deskWin.openItem(deskWin.contextItem)
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.contextItem.isDir
                        iconName: "terminal"
                        labelText: Translation.tr("Terminal here")
                        onTriggered: () => Quickshell.execDetached(["kitty", "--directory", deskWin.contextItem.path])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null
                        iconName: "content_copy"
                        labelText: Translation.tr("Copy path")
                        onTriggered: () => Quickshell.execDetached(["wl-copy", deskWin.contextItem.path])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null
                        iconName: "edit"
                        labelText: Translation.tr("Rename...")
                        onTriggered: () => {
                            deskWin.renameTarget = deskWin.contextItem;
                            renameInput.text = deskWin.contextItem.name;
                            deskWin.renameOpen = true;
                            renameInput.forceActiveFocus();
                            renameInput.selectAll();
                        }
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null
                        iconName: "delete"
                        labelText: Translation.tr("Move to Trash")
                        onTriggered: () => {
                            Quickshell.execDetached(["gio", "trash", deskWin.contextItem.path]);
                            refreshDelay.restart();
                        }
                    }

                    // Empty desktop actions
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "create_new_folder"
                        labelText: Translation.tr("New Folder")
                        onTriggered: () => {
                            Quickshell.execDetached(["bash", "-c", "mkdir -p \"$HOME/Desktop/New Folder $(date +%H%M%S)\""]);
                            refreshDelay.restart();
                        }
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "note_add"
                        labelText: Translation.tr("New Text File")
                        onTriggered: () => {
                            Quickshell.execDetached(["bash", "-c", "touch \"$HOME/Desktop/New File $(date +%H%M%S).txt\""]);
                            refreshDelay.restart();
                        }
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "terminal"
                        labelText: Translation.tr("Terminal here")
                        onTriggered: () => Quickshell.execDetached(["bash", "-c", "kitty --directory \"$HOME/Desktop\""])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "folder_open"
                        labelText: Translation.tr("Open in Dolphin")
                        onTriggered: () => Quickshell.execDetached(["bash", "-c", "dolphin \"$HOME/Desktop\""])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "grid_view"
                        labelText: Translation.tr("Toggle Float / Tile")
                        onTriggered: () => Quickshell.execDetached(["bash", "-c", "\"$HOME/.local/bin/hypr-ws-mode.py\" toggle"])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "wallpaper"
                        labelText: Translation.tr("Change Wallpaper")
                        onTriggered: () => Quickshell.execDetached(["hyprctl", "dispatch", "hl.dsp.global(\"quickshell:wallpaperSelectorToggle\")"])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: "refresh"
                        labelText: Translation.tr("Refresh Desktop")
                        onTriggered: () => root.refresh()
                    }
                }
            }

            // Inline Rename Dialog
            Rectangle {
                visible: deskWin.renameOpen
                anchors.centerIn: parent
                width: 340
                height: 120
                radius: Appearance.rounding.large
                color: Appearance.colors.colLayer0
                border.width: 1
                border.color: Appearance.colors.colPrimary

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 10

                    StyledText {
                        text: Translation.tr("Rename")
                        font.weight: Font.DemiBold
                        color: Appearance.colors.colOnLayer0
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 34
                        radius: Appearance.rounding.small
                        color: Appearance.colors.colLayer1
                        border.width: 1
                        border.color: Appearance.colors.colLayer0Border

                        TextInput {
                            id: renameInput
                            anchors.fill: parent
                            anchors.margins: 8
                            color: Appearance.colors.colOnLayer0
                            font.pixelSize: Appearance.font.pixelSize.small
                            clip: true
                            Keys.onEscapePressed: deskWin.renameOpen = false
                            Keys.onReturnPressed: {
                                const nextName = renameInput.text.trim();
                                if (nextName.length > 0 && deskWin.renameTarget && !nextName.includes("/")) {
                                    Quickshell.execDetached(["mv", deskWin.renameTarget.path, deskWin.renameTarget.path.replace(/[^/]+$/, nextName)]);
                                    refreshDelay.restart();
                                }
                                deskWin.renameOpen = false;
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Item { Layout.fillWidth: true }
                        RippleButton {
                            implicitWidth: 80
                            implicitHeight: 28
                            buttonRadius: Appearance.rounding.small
                            onClicked: deskWin.renameOpen = false
                            contentItem: StyledText {
                                anchors.centerIn: parent
                                text: Translation.tr("Cancel")
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Appearance.colors.colOnLayer0
                            }
                        }
                        RippleButton {
                            implicitWidth: 80
                            implicitHeight: 28
                            buttonRadius: Appearance.rounding.small
                            colBackground: Appearance.colors.colPrimary
                            onClicked: {
                                const nextName = renameInput.text.trim();
                                if (nextName.length > 0 && deskWin.renameTarget && !nextName.includes("/")) {
                                    Quickshell.execDetached(["mv", deskWin.renameTarget.path, deskWin.renameTarget.path.replace(/[^/]+$/, nextName)]);
                                    refreshDelay.restart();
                                }
                                deskWin.renameOpen = false;
                            }
                            contentItem: StyledText {
                                anchors.centerIn: parent
                                text: Translation.tr("Save")
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Appearance.m3colors.m3onPrimary
                            }
                        }
                    }
                }
            }

            Timer {
                id: refreshDelay
                interval: 250
                onTriggered: root.refresh()
            }
        }
    }
}

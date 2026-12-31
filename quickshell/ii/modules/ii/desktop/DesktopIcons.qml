pragma ComponentBehavior: Bound
import qs
import qs.services
import qs.modules.common
import qs.modules.common.functions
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
    property bool showHome: true
    property bool showTrash: true
    property int gridMaxRows: 8

    function refresh() {
        listProc.running = true;
    }

    Component.onCompleted: refresh()

    Timer {
        interval: 8000
        running: true
        repeat: true
        onTriggered: {
            if (!root.anyInteractionActive) root.refresh();
        }
    }
    property bool anyInteractionActive: false

    Process {
        id: listProc
        command: ["bash", "-c", `"$HOME/.local/bin/desktop-icons-helper.py" list ${root.gridMaxRows}`]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const obj = JSON.parse(text);
                    root.showHome = obj.showHome ?? true;
                    root.showTrash = obj.showTrash ?? true;
                    root.desktopItems = obj.items ?? [];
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
            WlrLayershell.keyboardFocus: (deskWin.renameOpen || deskWin.selectedIds.length > 0 || deskWin.menuOpen) ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
            color: "transparent"

            readonly property int cellW: 96
            readonly property int cellH: 104
            readonly property int maxCols: Math.max(1, Math.floor(deskCanvas.width / cellW))
            readonly property int maxRows: Math.max(1, Math.floor(deskCanvas.height / cellH))

            onMaxRowsChanged: {
                if (maxRows > 0 && root.gridMaxRows !== maxRows) {
                    root.gridMaxRows = maxRows;
                }
            }

            property var selectedIds: []
            property bool selecting: false
            property real selStartX: 0
            property real selStartY: 0
            property real selCurrX: 0
            property real selCurrY: 0

            property bool dragging: false
            property real dragDx: 0
            property real dragDy: 0

            property bool menuOpen: false
            property real menuX: 0
            property real menuY: 0
            property var contextItem: null
            property bool renameOpen: false
            property var renameTarget: null

            function isSelected(id) {
                return selectedIds.indexOf(id) !== -1;
            }

            function selectedRealPaths() {
                const out = [];
                for (const it of root.desktopItems) {
                    if (isSelected(it.id) && !it.isVirtual) out.push(it.path);
                }
                return out;
            }

            function openItem(item) {
                if (!item) return;
                if (item.isTrash) {
                    Quickshell.execDetached(["dolphin", "trash:/"]);
                } else if (item.isHome) {
                    Quickshell.execDetached(["dolphin", item.path]);
                } else if (item.isDesktop) {
                    const base = item.name.replace(/\.desktop$/, "");
                    Quickshell.execDetached(["gtk-launch", base]);
                } else {
                    Quickshell.execDetached(["xdg-open", item.path]);
                }
            }

            function runHelper(args) {
                const escaped = args.map(a => "'" + String(a).replace(/'/g, "'\\''") + "'").join(" ");
                Quickshell.execDetached(["bash", "-c", `"$HOME/.local/bin/desktop-icons-helper.py" ${escaped}`]);
                refreshDelay.restart();
            }

            onSelectingChanged: root.anyInteractionActive = selecting || dragging || renameOpen
            onDraggingChanged: root.anyInteractionActive = selecting || dragging || renameOpen
            onRenameOpenChanged: root.anyInteractionActive = selecting || dragging || renameOpen

            function finishDrag(dropX, dropY) {
                const dragged = root.desktopItems.filter(it => isSelected(it.id));
                if (dragged.length === 0) return;

                // Check drop onto Trash or Folder (not in dragged set)
                for (const target of root.desktopItems) {
                    if (isSelected(target.id)) continue;
                    const tx = target.col * cellW;
                    const ty = target.row * cellH;
                    if (dropX >= tx && dropX <= tx + cellW && dropY >= ty && dropY <= ty + cellH) {
                        const realPaths = selectedRealPaths();
                        if (realPaths.length > 0) {
                            const removedPaths = new Set(realPaths);
                            if (target.isTrash) {
                                root.desktopItems = root.desktopItems.filter(it => !removedPaths.has(it.path));
                                runHelper(["trash"].concat(realPaths));
                                selectedIds = [];
                                return;
                            } else if (target.isDir) {
                                root.desktopItems = root.desktopItems.filter(it => !removedPaths.has(it.path));
                                runHelper(["move-into", target.path].concat(realPaths));
                                selectedIds = [];
                                return;
                            }
                        }
                    }
                }

                // Otherwise snap dragged icons to nearest unoccupied grid cells
                const occupied = {};
                for (const it of root.desktopItems) {
                    if (!isSelected(it.id)) {
                        occupied[`${it.col},${it.row}`] = true;
                    }
                }

                const dCol = Math.round(dragDx / cellW);
                const dRow = Math.round(dragDy / cellH);
                const updates = {};

                for (const it of dragged) {
                    let nc = Math.max(0, Math.min(maxCols - 1, it.col + dCol));
                    let nr = Math.max(0, Math.min(maxRows - 1, it.row + dRow));
                    if (occupied[`${nc},${nr}`]) {
                        // Find nearest free slot
                        let found = false;
                        for (let rad = 1; rad < 20 && !found; rad++) {
                            for (let dc = -rad; dc <= rad && !found; dc++) {
                                for (let dr = -rad; dr <= rad && !found; dr++) {
                                    const cc = nc + dc;
                                    const rr = nr + dr;
                                    if (cc >= 0 && cc < maxCols && rr >= 0 && rr < maxRows && !occupied[`${cc},${rr}`]) {
                                        nc = cc;
                                        nr = rr;
                                        found = true;
                                    }
                                }
                            }
                        }
                    }
                    occupied[`${nc},${nr}`] = true;
                    updates[it.id] = [nc, nr];
                }

                // Optimistically update in-memory grid coordinates immediately (eliminates snap-back flicker)
                root.desktopItems = root.desktopItems.map(it => {
                    if (updates[it.id]) {
                        return Object.assign({}, it, { col: updates[it.id][0], row: updates[it.id][1] });
                    }
                    return it;
                });

                const escaped = ["save-positions", JSON.stringify(updates)]
                    .map(a => "'" + String(a).replace(/'/g, "'\\''") + "'")
                    .join(" ");
                Quickshell.execDetached(["bash", "-c", `"$HOME/.local/bin/desktop-icons-helper.py" ${escaped}`]);
            }

            // Full-screen background area for marquee selection & empty desktop right-click
            Item {
                id: deskCanvas
                anchors {
                    fill: parent
                    topMargin: 46
                    bottomMargin: 84
                    leftMargin: 14
                    rightMargin: 14
                }

                FocusScope {
                    id: keyScope
                    anchors.fill: parent
                    focus: !deskWin.renameOpen

                    Keys.onPressed: event => {
                        if (deskWin.renameOpen) return;

                        if (event.key === Qt.Key_Escape) {
                            deskWin.menuOpen = false;
                            deskWin.selectedIds = [];
                            event.accepted = true;
                        } else if (event.key === Qt.Key_Delete) {
                            const paths = deskWin.selectedRealPaths();
                            if (paths.length > 0) {
                                deskWin.runHelper(["trash"].concat(paths));
                                deskWin.selectedIds = [];
                            }
                            event.accepted = true;
                        } else if (event.key === Qt.Key_F2) {
                            if (deskWin.selectedIds.length === 1) {
                                const target = root.desktopItems.find(it => it.id === deskWin.selectedIds[0]);
                                if (target && !target.isVirtual) {
                                    deskWin.renameTarget = target;
                                    renameInput.text = target.name;
                                    deskWin.renameOpen = true;
                                    renameInput.forceActiveFocus();
                                    renameInput.selectAll();
                                }
                            }
                            event.accepted = true;
                        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                            for (const id of deskWin.selectedIds) {
                                const item = root.desktopItems.find(it => it.id === id);
                                if (item) deskWin.openItem(item);
                            }
                            event.accepted = true;
                        } else if (event.key === Qt.Key_F5) {
                            root.refresh();
                            event.accepted = true;
                        } else if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_A) {
                            deskWin.selectedIds = root.desktopItems.map(it => it.id);
                            event.accepted = true;
                        } else if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_C) {
                            const paths = deskWin.selectedRealPaths();
                            if (paths.length > 0) {
                                Quickshell.execDetached(["wl-copy", paths.join("\n")]);
                            }
                            event.accepted = true;
                        } else if ((event.modifiers & Qt.ControlModifier) && (event.modifiers & Qt.ShiftModifier) && event.key === Qt.Key_N) {
                            Quickshell.execDetached(["bash", "-c", "mkdir -p \"$HOME/Desktop/New Folder $(date +%H%M%S)\""]);
                            refreshDelay.restart();
                            event.accepted = true;
                        }
                    }
                }

                MouseArea {
                    id: bgMouse
                    anchors.fill: parent
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onPressed: mouse => {
                        deskWin.menuOpen = false;
                        keyScope.forceActiveFocus();
                        if (mouse.button === Qt.RightButton) {
                            deskWin.contextItem = null;
                            deskWin.menuX = Math.min(mouse.x + deskCanvas.x, deskWin.width - 240);
                            deskWin.menuY = Math.min(mouse.y + deskCanvas.y, deskWin.height - 340);
                            deskWin.menuOpen = true;
                            return;
                        }
                        if (mouse.button === Qt.LeftButton) {
                            if (!(mouse.modifiers & Qt.ControlModifier)) {
                                deskWin.selectedIds = [];
                            }
                            deskWin.selStartX = mouse.x;
                            deskWin.selStartY = mouse.y;
                            deskWin.selCurrX = mouse.x;
                            deskWin.selCurrY = mouse.y;
                            deskWin.selecting = true;
                        }
                    }
                    onPositionChanged: mouse => {
                        if (!deskWin.selecting) return;
                        deskWin.selCurrX = mouse.x;
                        deskWin.selCurrY = mouse.y;
                        const rx1 = Math.min(deskWin.selStartX, deskWin.selCurrX);
                        const ry1 = Math.min(deskWin.selStartY, deskWin.selCurrY);
                        const rx2 = Math.max(deskWin.selStartX, deskWin.selCurrX);
                        const ry2 = Math.max(deskWin.selStartY, deskWin.selCurrY);
                        if (rx2 - rx1 < 4 && ry2 - ry1 < 4) return;

                        const nextSel = [];
                        for (const it of root.desktopItems) {
                            const ix1 = it.col * deskWin.cellW + 4;
                            const iy1 = it.row * deskWin.cellH + 4;
                            const ix2 = ix1 + deskWin.cellW - 8;
                            const iy2 = iy1 + deskWin.cellH - 8;
                            if (ix1 < rx2 && ix2 > rx1 && iy1 < ry2 && iy2 > ry1) {
                                nextSel.push(it.id);
                            }
                        }
                        deskWin.selectedIds = nextSel;
                    }
                    onReleased: {
                        deskWin.selecting = false;
                    }
                }

                // Desktop Icons Repeater (free grid positioning)
                Repeater {
                    model: root.desktopItems

                    delegate: Item {
                        id: tile
                        required property var modelData
                        readonly property bool selected: deskWin.isSelected(modelData.id)
                        readonly property bool isBeingDragged: deskWin.dragging && selected

                        x: modelData.col * deskWin.cellW + (isBeingDragged ? deskWin.dragDx : 0)
                        y: modelData.row * deskWin.cellH + (isBeingDragged ? deskWin.dragDy : 0)
                        z: isBeingDragged ? 50 : 1
                        width: deskWin.cellW
                        height: deskWin.cellH
                        opacity: isBeingDragged ? 0.82 : 1.0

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
                            property real pressCanvasX: 0
                            property real pressCanvasY: 0
                            property bool maybeDrag: false

                            onPressed: mouse => {
                                deskWin.menuOpen = false;
                                keyScope.forceActiveFocus();
                                const pt = tile.mapToItem(deskCanvas, mouse.x, mouse.y);
                                if (mouse.button === Qt.RightButton) {
                                    if (!tile.selected) {
                                        deskWin.selectedIds = [tile.modelData.id];
                                    }
                                    deskWin.contextItem = tile.modelData;
                                    deskWin.menuX = Math.min(pt.x + deskCanvas.x, deskWin.width - 240);
                                    deskWin.menuY = Math.min(pt.y + deskCanvas.y, deskWin.height - 320);
                                    deskWin.menuOpen = true;
                                    return;
                                }
                                if (mouse.button === Qt.LeftButton) {
                                    if (mouse.modifiers & Qt.ControlModifier) {
                                        if (tile.selected) {
                                            deskWin.selectedIds = deskWin.selectedIds.filter(id => id !== tile.modelData.id);
                                        } else {
                                            deskWin.selectedIds = deskWin.selectedIds.concat([tile.modelData.id]);
                                        }
                                    } else if (!tile.selected) {
                                        deskWin.selectedIds = [tile.modelData.id];
                                    }
                                    pressCanvasX = pt.x;
                                    pressCanvasY = pt.y;
                                    maybeDrag = true;
                                }
                            }
                            onPositionChanged: mouse => {
                                if (!maybeDrag) return;
                                const pt = tile.mapToItem(deskCanvas, mouse.x, mouse.y);
                                const dx = pt.x - pressCanvasX;
                                const dy = pt.y - pressCanvasY;
                                if (!deskWin.dragging && Math.hypot(dx, dy) >= 8) {
                                    deskWin.dragging = true;
                                }
                                if (deskWin.dragging) {
                                    deskWin.dragDx = dx;
                                    deskWin.dragDy = dy;
                                }
                            }
                            onReleased: mouse => {
                                if (deskWin.dragging) {
                                    const pt = tile.mapToItem(deskCanvas, mouse.x, mouse.y);
                                    deskWin.finishDrag(pt.x, pt.y);
                                }
                                maybeDrag = false;
                                deskWin.dragging = false;
                                deskWin.dragDx = 0;
                                deskWin.dragDy = 0;
                            }
                            onDoubleClicked: {
                                maybeDrag = false;
                                deskWin.dragging = false;
                                deskWin.openItem(tile.modelData);
                            }
                        }
                    }
                }

                // Rubber-band Marquee Selection Rectangle
                Rectangle {
                    visible: deskWin.selecting && (width > 3 || height > 3)
                    z: 100
                    x: Math.min(deskWin.selStartX, deskWin.selCurrX)
                    y: Math.min(deskWin.selStartY, deskWin.selCurrY)
                    width: Math.abs(deskWin.selCurrX - deskWin.selStartX)
                    height: Math.abs(deskWin.selCurrY - deskWin.selStartY)
                    radius: 4
                    color: ColorUtils.transparentize(Appearance.colors.colPrimary, 0.78)
                    border.width: 1
                    border.color: Appearance.colors.colPrimary
                }
            }

            // Desktop / Icon Right-Click Context Menu
            Rectangle {
                visible: deskWin.menuOpen
                z: 200
                x: deskWin.menuX
                y: deskWin.menuY
                width: 235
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

                    // Multi-selection actions
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length > 1 && deskWin.selectedRealPaths().length > 0
                        iconName: "delete"
                        labelText: `${Translation.tr("Move selected to Trash")} (${deskWin.selectedRealPaths().length})`
                        onTriggered: () => {
                            deskWin.runHelper(["trash"].concat(deskWin.selectedRealPaths()));
                            deskWin.selectedIds = [];
                        }
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length > 1 && deskWin.selectedRealPaths().length > 0
                        iconName: "content_copy"
                        labelText: Translation.tr("Copy paths")
                        onTriggered: () => Quickshell.execDetached(["wl-copy", deskWin.selectedRealPaths().join("\n")])
                    }

                    // Single icon actions
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1
                        iconName: "open_in_new"
                        labelText: Translation.tr("Open")
                        onTriggered: () => deskWin.openItem(deskWin.contextItem)
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && deskWin.contextItem.isTrash
                        iconName: "delete_forever"
                        labelText: Translation.tr("Empty Trash")
                        onTriggered: () => deskWin.runHelper(["empty-trash"])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && deskWin.contextItem.isTrash
                        iconName: "visibility_off"
                        labelText: Translation.tr("Hide Trash icon")
                        onTriggered: () => deskWin.runHelper(["toggle-system", "trash"])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && deskWin.contextItem.isHome
                        iconName: "visibility_off"
                        labelText: Translation.tr("Hide Home icon")
                        onTriggered: () => deskWin.runHelper(["toggle-system", "home"])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && deskWin.contextItem.isDir
                        iconName: "terminal"
                        labelText: Translation.tr("Terminal here")
                        onTriggered: () => Quickshell.execDetached(["kitty", "--directory", deskWin.contextItem.path])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && !deskWin.contextItem.isVirtual
                        iconName: "content_copy"
                        labelText: Translation.tr("Copy path")
                        onTriggered: () => Quickshell.execDetached(["wl-copy", deskWin.contextItem.path])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && !deskWin.contextItem.isVirtual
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
                        visible: deskWin.contextItem !== null && deskWin.selectedIds.length <= 1 && !deskWin.contextItem.isVirtual
                        iconName: "delete"
                        labelText: Translation.tr("Move to Trash")
                        onTriggered: () => {
                            deskWin.runHelper(["trash", deskWin.contextItem.path]);
                            deskWin.selectedIds = [];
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
                        iconName: root.showHome ? "check_box" : "check_box_outline_blank"
                        labelText: Translation.tr("Show Home icon")
                        onTriggered: () => deskWin.runHelper(["toggle-system", "home"])
                    }
                    MenuItemRow {
                        visible: deskWin.contextItem === null
                        iconName: root.showTrash ? "check_box" : "check_box_outline_blank"
                        labelText: Translation.tr("Show Trash icon")
                        onTriggered: () => deskWin.runHelper(["toggle-system", "trash"])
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
                z: 250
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
                interval: 280
                onTriggered: root.refresh()
            }
        }
    }
}

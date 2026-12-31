pragma ComponentBehavior: Bound
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

BarGroup {
    id: root

    RowLayout {
        spacing: 2

        RippleButton {
            id: btn
            property string wsMode: "tile"

            function refreshMode() {
                modeProc.running = true;
            }

            Component.onCompleted: refreshMode()

            Connections {
                target: HyprlandData
                function onActiveWorkspaceChanged() {
                    btn.refreshMode();
                }
            }

            Process {
                id: modeProc
                command: ["bash", "-c", "\"$HOME/.local/bin/hypr-ws-mode.py\" status-json"]
                stdout: StdioCollector {
                    onStreamFinished: {
                        try {
                            const obj = JSON.parse(text);
                            if (obj && obj.mode) btn.wsMode = obj.mode;
                        } catch (e) {}
                    }
                }
            }

            Process {
                id: toggleProc
                command: ["bash", "-c", "\"$HOME/.local/bin/hypr-ws-mode.py\" toggle"]
                onExited: btn.refreshMode()
            }

            IpcHandler {
                target: "wsMode"
                function refresh(): void {
                    btn.refreshMode();
                }
            }

            implicitWidth: row.implicitWidth + 14
            implicitHeight: Appearance.sizes.baseBarHeight - 8
            buttonRadius: Appearance.rounding.full
            colBackground: btn.wsMode === "float" ? ColorUtils.transparentize(Appearance.colors.colPrimary, 0.78) : "transparent"
            onClicked: toggleProc.running = true

            contentItem: RowLayout {
                id: row
                anchors.centerIn: parent
                spacing: 4

                MaterialSymbol {
                    text: btn.wsMode === "float" ? "web_asset" : "grid_view"
                    iconSize: Appearance.font.pixelSize.normal
                    color: btn.wsMode === "float" ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer0
                }

                StyledText {
                    text: btn.wsMode === "float" ? Translation.tr("Float") : Translation.tr("Tile")
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    font.weight: Font.Medium
                    color: btn.wsMode === "float" ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer0
                }
            }
        }

        RippleButton {
            id: snapBtn
            implicitWidth: Appearance.sizes.baseBarHeight - 8
            implicitHeight: Appearance.sizes.baseBarHeight - 8
            buttonRadius: Appearance.rounding.full
            colBackground: "transparent"
            onClicked: Quickshell.execDetached(["qs", "-c", "ii", "ipc", "call", "snapLayouts", "toggle"])

            contentItem: MaterialSymbol {
                anchors.centerIn: parent
                text: "dashboard_customize"
                iconSize: Appearance.font.pixelSize.normal
                color: Appearance.colors.colOnLayer0
            }
        }
    }
}

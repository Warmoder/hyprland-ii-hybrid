#define WLR_USE_UNSTABLE

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <string>

#include <hyprland/src/SharedDefs.hpp>
#include <hyprland/src/config/ConfigValue.hpp>
#include <hyprland/src/config/shared/actions/ConfigActions.hpp>
#include <hyprland/src/config/shared/complex/ComplexDataTypes.hpp>
#include <hyprland/src/desktop/state/FocusState.hpp>
#include <hyprland/src/desktop/state/ViewHitTester.hpp>
#include <hyprland/src/desktop/state/ViewState.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/window/WindowPresentation.hpp>
#include <hyprland/src/devices/IPointer.hpp>
#include <hyprland/src/event/EventBus.hpp>
#include <hyprland/src/helpers/math/Direction.hpp>
#include <hyprland/src/input/Keys.hpp>
#include <hyprland/src/layout/LayoutManager.hpp>
#include <hyprland/src/layout/supplementary/DragController.hpp>
#include <hyprland/src/layout/target/Target.hpp>
#include <hyprland/src/managers/eventLoop/EventLoopManager.hpp>
#include <hyprland/src/managers/fullscreen/FullscreenController.hpp>
#include <hyprland/src/managers/fullscreen/FullscreenTypes.hpp>
#include <hyprland/src/managers/input/InputManager.hpp>
#include <hyprland/src/output/Monitor.hpp>
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/render/Renderer.hpp>
#include <hyprland/src/render/decorations/DecorationPositioner.hpp>
#include <hyprland/src/render/pass/BorderPassElement.hpp>
#include <hyprland/src/render/pass/RectPassElement.hpp>
#include <hyprland/src/state/MonitorState.hpp>
#include <hyprland/src/workspace/HLWorkspace.hpp>

inline HANDLE PHANDLE = nullptr;

namespace {

    enum eSnapZone : uint8_t {
        ZONE_NONE = 0,
        ZONE_LEFT,
        ZONE_RIGHT,
        ZONE_TOP_LEFT,
        ZONE_TOP_RIGHT,
        ZONE_BOTTOM_LEFT,
        ZONE_BOTTOM_RIGHT,
        ZONE_MAXIMIZE,
        ZONE_TILE_LEFT,
        ZONE_TILE_RIGHT,
        ZONE_TILE_CENTER,
    };

    bool isTileZone(eSnapZone zone) {
        return zone == ZONE_TILE_LEFT || zone == ZONE_TILE_RIGHT || zone == ZONE_TILE_CENTER;
    }

    bool shiftHeld() {
        if (!g_pInputManager)
            return false;
        return (sc<uint8_t>(g_pInputManager->getModsFromAllKBs()) & sc<uint8_t>(Input::HL_MODIFIER_SHIFT)) != 0;
    }

    struct SHyprSnapState {
        bool                dragActive       = false;
        bool                startedTiled     = false;
        PHLWINDOWREF        dragWin;
        Vector2D            startCursor;
        Vector2D            lastCursor;
        double              maxDragDist      = 0.0;

        eSnapZone           previewZone      = ZONE_NONE;
        PHLMONITORREF       previewMon;
        CBox                previewBox;
        bool                previewVisible   = false;

        CHyprSignalListener dragMotionListener;
        CHyprSignalListener dragEndedListener;
        CHyprSignalListener renderStageListener;
        CHyprSignalListener windowOpenListener;
        CHyprSignalListener configReloadedListener;
        CHyprSignalListener mouseButtonListener;
        CHyprSignalListener windowActiveListener;
    };

    SHyprSnapState g_state;

    PHLMONITOR findMonitorAt(const Vector2D& pos) {
        const auto& monitors = State::monitorState()->monitors();
        for (const auto& mon : monitors) {
            if (!mon || !mon->m_enabled)
                continue;
            if (mon->logicalBox().containsPoint(pos))
                return mon;
        }
        if (auto focused = Desktop::focusState()->monitor(); focused && focused->m_enabled)
            return focused;
        for (const auto& mon : monitors) {
            if (mon && mon->m_enabled)
                return mon;
        }
        return nullptr;
    }

    Config::CCssGapData readCssGap(const char* name, int64_t fallback) {
        CConfigValue<Config::IComplexConfigValue> val(name);
        if (const auto* gap = rc<const Config::CCssGapData*>(val.ptr()))
            return *gap;
        return Config::CCssGapData(fallback);
    }

    int readIntOption(const char* name, int fallback) {
        CConfigValue<Config::INTEGER> val(name);
        return val.ptr() ? sc<int>(*val) : fallback;
    }

    eSnapZone detectSnapZone(const PHLMONITOR& mon, const Vector2D& cursor, double maxDragDist, bool startedTiled, int wsTiledCount, bool shiftDown) {
        if (!mon || maxDragDist < 14.0)
            return ZONE_NONE;

        const CBox MB = mon->logicalBox();
        const CBox WA = mon->logicalBoxMinusReserved();
        if (WA.w <= 0.0 || WA.h <= 0.0)
            return ZONE_NONE;

        if (!startedTiled && shiftDown) {
            if (wsTiledCount >= 1 && cursor.x < WA.x + WA.w * 0.40)
                return ZONE_TILE_LEFT;
            if (wsTiledCount >= 1 && cursor.x > WA.x + WA.w * 0.60)
                return ZONE_TILE_RIGHT;
            return ZONE_TILE_CENTER;
        }

        const double leftX       = std::max(MB.x + 26.0, WA.x + 18.0);
        const double rightX      = std::min(MB.x + MB.w - 26.0, WA.x + WA.w - 18.0);
        const double topMaxY     = (WA.y > MB.y + 4.0) ? (WA.y + 4.0) : (MB.y + 18.0);
        const double bottomMinY  = std::min(MB.y + MB.h, WA.y + WA.h) - 22.0;
        const double cornerBandY = std::min(130.0, WA.h * 0.22);
        const double cornerPadX  = 80.0;

        if (cursor.x <= leftX) {
            if (cursor.y <= WA.y + cornerBandY)
                return ZONE_TOP_LEFT;
            if (cursor.y >= WA.y + WA.h - cornerBandY)
                return ZONE_BOTTOM_LEFT;
            return ZONE_LEFT;
        }

        if (cursor.x >= rightX) {
            if (cursor.y <= WA.y + cornerBandY)
                return ZONE_TOP_RIGHT;
            if (cursor.y >= WA.y + WA.h - cornerBandY)
                return ZONE_BOTTOM_RIGHT;
            return ZONE_RIGHT;
        }

        if (cursor.y <= topMaxY) {
            if (cursor.x <= WA.x + cornerPadX)
                return ZONE_TOP_LEFT;
            if (cursor.x >= WA.x + WA.w - cornerPadX)
                return ZONE_TOP_RIGHT;
            return ZONE_MAXIMIZE;
        }

        if (!startedTiled && cursor.y >= bottomMinY && cursor.x > WA.x + cornerPadX && cursor.x < WA.x + WA.w - cornerPadX) {
            return ZONE_TILE_CENTER;
        }

        return ZONE_NONE;
    }

    CBox computeSlotBox(const PHLMONITOR& mon, eSnapZone zone) {
        if (!mon || zone == ZONE_NONE)
            return {};

        const CBox                 WA      = mon->logicalBoxMinusReserved();
        const Config::CCssGapData  gapsOut = readCssGap("general:gaps_out", 10);
        const Config::CCssGapData  gapsIn  = readCssGap("general:gaps_in", 4);

        const double x0   = WA.x + gapsOut.m_left;
        const double y0   = WA.y + gapsOut.m_top;
        const double x1   = WA.x + WA.w - gapsOut.m_right;
        const double y1   = WA.y + WA.h - gapsOut.m_bottom;
        const double midX = std::round((x0 + x1) * 0.5);
        const double midY = std::round((y0 + y1) * 0.5);

        const double lx0   = std::round(x0);
        const double lx1   = std::round(midX - gapsIn.m_right);
        const double rx0   = std::round(midX + gapsIn.m_left);
        const double rx1   = std::round(x1);
        const double ty0   = std::round(y0);
        const double ty1   = std::round(midY - gapsIn.m_bottom);
        const double by0   = std::round(midY + gapsIn.m_top);
        const double by1   = std::round(y1);
        const double fullX = std::round(x0);
        const double fullY = std::round(y0);
        const double fullW = std::round(x1) - fullX;
        const double fullH = std::round(y1) - fullY;

        switch (zone) {
            case ZONE_LEFT:
            case ZONE_TILE_LEFT:
                return CBox{lx0, fullY, std::max(120.0, lx1 - lx0), std::max(80.0, fullH)};
            case ZONE_RIGHT:
            case ZONE_TILE_RIGHT:
                return CBox{rx0, fullY, std::max(120.0, rx1 - rx0), std::max(80.0, fullH)};
            case ZONE_TOP_LEFT:
                return CBox{lx0, ty0, std::max(120.0, lx1 - lx0), std::max(80.0, ty1 - ty0)};
            case ZONE_TOP_RIGHT:
                return CBox{rx0, ty0, std::max(120.0, rx1 - rx0), std::max(80.0, ty1 - ty0)};
            case ZONE_BOTTOM_LEFT:
                return CBox{lx0, by0, std::max(120.0, lx1 - lx0), std::max(80.0, by1 - by0)};
            case ZONE_BOTTOM_RIGHT:
                return CBox{rx0, by0, std::max(120.0, rx1 - rx0), std::max(80.0, by1 - by0)};
            case ZONE_MAXIMIZE:
            case ZONE_TILE_CENTER:
                return CBox{fullX, fullY, std::max(120.0, fullW), std::max(80.0, fullH)};
            default:
                return {};
        }
    }

    void damagePreviewBox(const CBox& box) {
        if (box.w <= 0.0 || box.h <= 0.0)
            return;
        CBox expanded{box.x - 16.0, box.y - 16.0, box.w + 32.0, box.h + 32.0};
        g_pHyprRenderer->damageBox(expanded);
    }

    void clearPreview() {
        if (g_state.previewVisible)
            damagePreviewBox(g_state.previewBox);
        g_state.previewVisible = false;
        g_state.previewZone    = ZONE_NONE;
        g_state.previewMon.reset();
        g_state.previewBox = {};
    }

    void updatePreview(const PHLMONITOR& mon, eSnapZone zone) {
        if (zone == ZONE_NONE || !mon) {
            clearPreview();
            return;
        }

        const CBox slot = computeSlotBox(mon, zone);
        if (slot.w <= 0.0 || slot.h <= 0.0) {
            clearPreview();
            return;
        }

        const bool unchanged = g_state.previewVisible && g_state.previewZone == zone && g_state.previewMon.lock() == mon &&
            std::abs(g_state.previewBox.x - slot.x) < 0.5 && std::abs(g_state.previewBox.y - slot.y) < 0.5 &&
            std::abs(g_state.previewBox.w - slot.w) < 0.5 && std::abs(g_state.previewBox.h - slot.h) < 0.5;
        if (unchanged)
            return;

        if (g_state.previewVisible)
            damagePreviewBox(g_state.previewBox);

        g_state.previewVisible = true;
        g_state.previewZone    = zone;
        g_state.previewMon     = mon;
        g_state.previewBox     = slot;
        damagePreviewBox(g_state.previewBox);
    }

    void seedReasonableFloatingSize(const PHLWINDOW& win) {
        if (!win || !validMapped(win) || win->isFloating())
            return;
        auto target = win->layoutTarget();
        if (!target)
            return;

        auto mon = win->m_monitor.lock();
        if (!mon)
            mon = Desktop::focusState()->monitor();
        if (!mon)
            return;

        const CBox     WA   = mon->logicalBoxMinusReserved();
        const Vector2D prev = target->lastFloatingSize();
        const bool     badSize =
            (prev.x < 120.0 || prev.y < 120.0 || prev.x >= WA.w * 0.94 || prev.y >= WA.h * 0.94);
        if (!badSize)
            return;

        const Vector2D seeded{
            std::max(600.0, std::round(WA.w * 0.68)),
            std::max(440.0, std::round(WA.h * 0.72)),
        };
        target->rememberFloatingSize(seeded);
    }

    void applyFloatingBox(const PHLWINDOW& win, const CBox& outerSlot) {
        if (!win)
            return;

        const auto fs = Fullscreen::controller()->getFullscreenModes(win);
        if (fs.internal != Fullscreen::FSMODE_NONE || fs.client != Fullscreen::FSMODE_NONE) {
            (void)Config::Actions::fullscreenWindow(Fullscreen::FSMODE_NONE, Fullscreen::FSMODE_NONE, false, win);
        }

        if (!win->isFloating())
            (void)Config::Actions::floatWindow(Config::Actions::TOGGLE_ACTION_ENABLE, win);

        const int         border = win->presentation().borderSize();
        const SBoxExtents ext    = g_pDecorationPositioner->getWindowDecorationReserved(win);

        const double cx = std::round(outerSlot.x + border + ext.topLeft.x);
        const double cy = std::round(outerSlot.y + border + ext.topLeft.y);
        const double cw = std::max(180.0, std::round(outerSlot.w - 2.0 * border - ext.topLeft.x - ext.bottomRight.x));
        const double ch = std::max(120.0, std::round(outerSlot.h - 2.0 * border - ext.topLeft.y - ext.bottomRight.y));

        (void)Config::Actions::resize(Vector2D{cw, ch}, false, win);
        (void)Config::Actions::move(Vector2D{cx, cy}, false, win);
    }

    void detachSoleTiledWindow(const PHLWINDOW& win, const PHLMONITOR& mon, const Vector2D& dropCursor) {
        if (!win || !mon)
            return;

        const CBox     WA     = mon->logicalBoxMinusReserved();
        auto           target = win->layoutTarget();
        Vector2D       size   = target ? target->lastFloatingSize() : Vector2D{0.0, 0.0};
        if (size.x < 320.0 || size.y < 240.0 || size.x >= WA.w * 0.92 || size.y >= WA.h * 0.92) {
            size.x = std::max(600.0, std::round(WA.w * 0.68));
            size.y = std::max(440.0, std::round(WA.h * 0.72));
        }

        const Config::CCssGapData gapsOut = readCssGap("general:gaps_out", 10);
        const SBoxExtents         ext     = g_pDecorationPositioner->getWindowDecorationReserved(win);
        const int                 border  = win->presentation().borderSize();

        const double outerW = std::min(WA.w - gapsOut.m_left - gapsOut.m_right, size.x + 2.0 * border + ext.topLeft.x + ext.bottomRight.x);
        const double outerH = std::min(WA.h - gapsOut.m_top - gapsOut.m_bottom, size.y + 2.0 * border + ext.topLeft.y + ext.bottomRight.y);

        const double minX = WA.x + gapsOut.m_left;
        const double maxX = std::max(minX, WA.x + WA.w - gapsOut.m_right - outerW);
        const double minY = WA.y + gapsOut.m_top;
        const double maxY = std::max(minY, WA.y + WA.h - gapsOut.m_bottom - outerH);

        const double ox = std::clamp(std::round(dropCursor.x - outerW * 0.5), minX, maxX);
        const double oy = std::clamp(std::round(dropCursor.y - std::max(18.0, ext.topLeft.y * 0.5)), minY, maxY);

        applyFloatingBox(win, CBox{ox, oy, outerW, outerH});
    }

    void dockIntoTiling(const PHLWINDOW& win, const PHLMONITOR& mon, eSnapZone zone) {
        if (!win || !mon)
            return;

        const auto fs = Fullscreen::controller()->getFullscreenModes(win);
        if (fs.internal != Fullscreen::FSMODE_NONE || fs.client != Fullscreen::FSMODE_NONE) {
            (void)Config::Actions::fullscreenWindow(Fullscreen::FSMODE_NONE, Fullscreen::FSMODE_NONE, false, win);
        }

        if (mon->m_activeWorkspace && win->m_workspace != mon->m_activeWorkspace)
            (void)Config::Actions::moveToWorkspace(mon->m_activeWorkspace, false, win);

        (void)Config::Actions::focus(win);

        if (win->isFloating())
            (void)Config::Actions::floatWindow(Config::Actions::TOGGLE_ACTION_DISABLE, win);

        if (zone == ZONE_TILE_LEFT || zone == ZONE_TILE_RIGHT) {
            const CBox         WA     = mon->logicalBoxMinusReserved();
            const PHLWINDOWREF winRef = win;
            g_pEventLoopManager->doLater([winRef, WA, zone]() {
                const PHLWINDOW w = winRef.lock();
                if (!w || !validMapped(w) || w->isFloating())
                    return;
                const double midX = w->geometricBox(Desktop::View::IGeometric::GEOMETRIC_GOAL).middle().x;
                if (zone == ZONE_TILE_LEFT && midX > WA.x + WA.w * 0.52) {
                    (void)Config::Actions::swapInDirection(Math::DIRECTION_LEFT, w);
                } else if (zone == ZONE_TILE_RIGHT && midX < WA.x + WA.w * 0.48) {
                    (void)Config::Actions::swapInDirection(Math::DIRECTION_RIGHT, w);
                }
            });
        }
    }

    void onDragMotion() {
        const auto& dc     = g_layoutManager->dragController();
        const auto  target = dc->target();
        const auto  win    = target ? target->window() : nullptr;

        if (!win || !dc->dragThresholdReached() || dc->mode() != MBIND_MOVE) {
            clearPreview();
            return;
        }

        const Vector2D cursor = g_pInputManager->getMouseCoordsInternal();
        if (!g_state.dragActive || g_state.dragWin.lock() != win) {
            g_state.dragActive   = true;
            g_state.dragWin      = win;
            g_state.startedTiled = dc->draggingTiled() || !win->isFloating();
            g_state.startCursor  = cursor;
            g_state.lastCursor   = cursor;
            g_state.maxDragDist  = 0.0;
        } else {
            g_state.lastCursor  = cursor;
            g_state.maxDragDist = std::max(g_state.maxDragDist, cursor.distance(g_state.startCursor));
        }

        const PHLMONITOR mon          = findMonitorAt(cursor);
        const auto       ws           = mon ? mon->m_activeWorkspace : win->m_workspace;
        const int        wsTiledCount = ws ? ws->getWindowCount(true) : 0;
        const eSnapZone  zone         = detectSnapZone(mon, cursor, g_state.maxDragDist, g_state.startedTiled, wsTiledCount, shiftHeld());
        updatePreview(mon, zone);
    }

    void onDragEnded() {
        const bool          wasActive    = g_state.dragActive;
        const bool          startedTiled = g_state.startedTiled;
        const double        maxDist      = g_state.maxDragDist;
        const Vector2D      dropCursor   = g_state.lastCursor;
        const PHLWINDOWREF  winRef       = g_state.dragWin;
        const PHLMONITORREF monRef       = g_state.previewMon;
        const eSnapZone     prevZone     = g_state.previewZone;
        const bool          shiftAtDrop  = shiftHeld();

        g_state.dragActive   = false;
        g_state.startedTiled = false;
        g_state.dragWin.reset();
        g_state.maxDragDist  = 0.0;
        clearPreview();

        if (!wasActive)
            return;

        g_pEventLoopManager->doLater([winRef, monRef, prevZone, startedTiled, maxDist, dropCursor, shiftAtDrop]() {
            const PHLWINDOW win = winRef.lock();
            if (!win || !validMapped(win) || win->isHidden())
                return;

            PHLMONITOR mon = monRef.lock();
            if (!mon)
                mon = findMonitorAt(dropCursor);
            if (!mon)
                return;

            const auto      ws           = mon->m_activeWorkspace ? mon->m_activeWorkspace : win->m_workspace;
            const int       wsTiledCount = ws ? ws->getWindowCount(true) : 0;
            const eSnapZone zone         = (shiftAtDrop && !startedTiled)
                ? detectSnapZone(mon, dropCursor, maxDist, startedTiled, wsTiledCount, true)
                : prevZone;

            if (zone != ZONE_NONE) {
                if (isTileZone(zone)) {
                    dockIntoTiling(win, mon, zone);
                    return;
                }

                if (mon->m_activeWorkspace && win->m_workspace != mon->m_activeWorkspace)
                    (void)Config::Actions::moveToWorkspace(mon->m_activeWorkspace, false, win);

                if (zone == ZONE_MAXIMIZE) {
                    (void)Config::Actions::fullscreenWindow(Fullscreen::FSMODE_MAXIMIZED, Fullscreen::FSMODE_MAXIMIZED, false, win);
                    return;
                }

                const CBox slot = computeSlotBox(mon, zone);
                if (slot.w > 0.0 && slot.h > 0.0)
                    applyFloatingBox(win, slot);
                return;
            }

            if (startedTiled && !shiftAtDrop && maxDist >= 48.0) {
                const int tiledCount = win->m_workspace ? win->m_workspace->getWindowCount(true) : 0;
                if (tiledCount <= 1)
                    detachSoleTiledWindow(win, mon, dropCursor);
            }
        });
    }

    void onRenderStage(const Event::SRenderStageEvent& e) {
        if (e.stage != RENDER_POST_WINDOWS || !g_state.previewVisible || g_state.previewZone == ZONE_NONE)
            return;

        const PHLMONITOR mon = g_state.previewMon.lock();
        if (!mon || e.monitor != mon)
            return;

        CBox box = g_state.previewBox.copy().translate(-mon->m_position).scale(mon->m_scale).round();
        if (box.w <= 0.0 || box.h <= 0.0)
            return;

        const int roundingOpt = readIntOption("decoration:rounding", 10);
        const int rounding    = std::clamp(sc<int>(std::round(roundingOpt * mon->m_scale)), 4, 24);
        const int borderSize  = std::max(1, sc<int>(std::round(2.0 * mon->m_scale)));

        const bool       tilingPreview = isTileZone(g_state.previewZone);
        const CHyprColor fillColor     = tilingPreview ? CHyprColor{0.18, 0.85, 0.62, 0.16} : CHyprColor{0.42, 0.72, 1.0, 0.16};
        const CHyprColor borderColor   = tilingPreview ? CHyprColor{0.35, 0.96, 0.72, 0.84} : CHyprColor{0.68, 0.88, 1.0, 0.78};

        auto& ctx = g_pHyprRenderer->context();

        CRectPassElement::SRectData rectData;
        rectData.box   = box;
        rectData.color = fillColor;
        rectData.round = rounding;
        g_pHyprRenderer->addPassElement(ctx, makeUnique<CRectPassElement>(rectData));

        CBorderPassElement::SBorderData borderData;
        borderData.box        = box;
        borderData.grad1      = Config::CGradientValueData{borderColor};
        borderData.round      = rounding;
        borderData.borderSize = borderSize;
        g_pHyprRenderer->addPassElement(ctx, makeUnique<CBorderPassElement>(borderData));
    }

    void connectDragListeners() {
        const auto& dc = g_layoutManager->dragController();
        if (!dc)
            return;
        g_state.dragMotionListener = dc->m_events.motion.listen([]() { onDragMotion(); });
        g_state.dragEndedListener  = dc->m_events.ended.listen([]() { onDragEnded(); });
    }

    bool boxesOverlap(const CBox& a, const CBox& b, double minPx = 16.0) {
        const double ox = std::min(a.x + a.w, b.x + b.w) - std::max(a.x, b.x);
        const double oy = std::min(a.y + a.h, b.y + b.h) - std::max(a.y, b.y);
        return ox >= minPx && oy >= minPx;
    }

    void tuckOverlappingFloats(const PHLWINDOW& tiledWin) {
        if (!tiledWin || !validMapped(tiledWin) || tiledWin->isHidden() || tiledWin->isFloating() || tiledWin->onSpecialWorkspace() || g_state.dragActive || !Desktop::windowState())
            return;

        const CBox             tiledBox = tiledWin->getFullWindowBoundingBox();
        std::vector<PHLWINDOW> toMinimize;

        for (const auto& w : Desktop::windowState()->windows()) {
            if (!w || w == tiledWin || !validMapped(w) || w->isHidden() || !w->isFloating())
                continue;
            if (w->m_workspace != tiledWin->m_workspace)
                continue;
            if (w->m_state & Desktop::View::WINDOW_STATE_PINNED)
                continue;
            if (w->backend().traits().modal || w->backend().parent() == tiledWin)
                continue;
            if (boxesOverlap(w->getFullWindowBoundingBox(), tiledBox, 16.0))
                toMinimize.push_back(w);
        }

        if (toMinimize.empty())
            return;

        for (const auto& w : toMinimize) {
            (void)Config::Actions::moveToWorkspace("special:minimized", true, w);
        }
        (void)Config::Actions::focus(tiledWin);
    }

    void onMouseButton(const IPointer::SButtonEvent& e) {
        if (e.state != WL_POINTER_BUTTON_STATE_PRESSED || g_state.dragActive || !g_pInputManager || !Desktop::viewState())
            return;

        if ((sc<uint8_t>(g_pInputManager->getModsFromAllKBs()) & sc<uint8_t>(Input::HL_MODIFIER_META)) != 0)
            return;

        const Vector2D   cursor = g_pInputManager->getMouseCoordsInternal();
        const PHLMONITOR mon    = findMonitorAt(cursor);
        if (!mon)
            return;

        Desktop::CViewHitTester hitTester(*Desktop::viewState());
        Vector2D                localCoords;
        PHLLS                   foundLayer = nullptr;
        if (hitTester.layerPopupSurfaceAt(cursor, mon, &localCoords, &foundLayer) ||
            hitTester.layerSurfaceAt(cursor, &mon->m_layerSurfaceLayers[3], &localCoords, &foundLayer) ||
            hitTester.layerSurfaceAt(cursor, &mon->m_layerSurfaceLayers[2], &localCoords, &foundLayer))
            return;

        PHLWINDOW hitWin = hitTester.windowAt(cursor, Desktop::View::ALLOW_FLOATING | Desktop::View::RESERVED_EXTENTS | Desktop::View::INPUT_EXTENTS);
        if (hitWin && validMapped(hitWin) && !hitWin->isFloating() && !hitWin->onSpecialWorkspace()) {
            PHLWINDOWREF ref = hitWin;
            g_pEventLoopManager->doLater([ref]() {
                if (auto w = ref.lock())
                    tuckOverlappingFloats(w);
            });
        }
    }

    void onWindowActive(PHLWINDOW win, Desktop::eFocusReason reason) {
        constexpr uint32_t EXPLICIT_ACTIVATE =
            sc<uint32_t>(Desktop::FOCUS_REASON_KEYBIND) |
            sc<uint32_t>(Desktop::FOCUS_REASON_DISPATCH_FOCUSWINDOW) |
            sc<uint32_t>(Desktop::FOCUS_REASON_SWITCH_TO_WINDOW_HARD) |
            sc<uint32_t>(Desktop::FOCUS_REASON_SWITCH_TO_WINDOW_SOFT);

        if (win && !win->isFloating() && !win->onSpecialWorkspace() && (sc<uint32_t>(reason) & EXPLICIT_ACTIVATE) != 0) {
            PHLWINDOWREF ref = win;
            g_pEventLoopManager->doLater([ref]() {
                if (auto w = ref.lock())
                    tuckOverlappingFloats(w);
            });
        }
    }

} // namespace

APICALL EXPORT std::string PLUGIN_API_VERSION() {
    return HYPRLAND_API_VERSION;
}

APICALL EXPORT PLUGIN_DESCRIPTION_INFO PLUGIN_INIT(HANDLE handle) {
    PHANDLE = handle;

    const std::string HASH        = __hyprland_api_get_hash();
    const std::string CLIENT_HASH = __hyprland_api_get_client_hash();
    if (HASH != CLIENT_HASH) {
        HyprlandAPI::addNotification(PHANDLE, "[hyprsnap] Version mismatch with running Hyprland!", CHyprColor{1.0, 0.25, 0.25, 1.0}, 5000);
        throw std::runtime_error("[hyprsnap] Version mismatch");
    }

    connectDragListeners();
    g_state.renderStageListener    = Event::bus()->m_events.render.stage.listen([](const Event::SRenderStageEvent& e) { onRenderStage(e); });
    g_state.windowOpenListener     = Event::bus()->m_events.window.open.listen([](PHLWINDOW win) { seedReasonableFloatingSize(win); });
    g_state.configReloadedListener = Event::bus()->m_events.config.reloaded.listen([]() { connectDragListeners(); });
    g_state.mouseButtonListener    = Event::bus()->m_events.input.mouse.button.listen([](IPointer::SButtonEvent e, Event::SCallbackInfo&) { onMouseButton(e); });
    g_state.windowActiveListener   = Event::bus()->m_events.window.active.listen([](PHLWINDOW w, Desktop::eFocusReason r) { onWindowActive(w, r); });

    if (Desktop::windowState()) {
        for (const auto& win : Desktop::windowState()->windows()) {
            seedReasonableFloatingSize(win);
        }
    }

    return {"hyprsnap", "Windows Aero Snap with live preview and smooth drag-tiling", "warmoder", "1.1.0"};
}

APICALL EXPORT void PLUGIN_EXIT() {
    g_state.dragActive = false;
    clearPreview();
    g_state.dragMotionListener.reset();
    g_state.dragEndedListener.reset();
    g_state.renderStageListener.reset();
    g_state.windowOpenListener.reset();
    g_state.configReloadedListener.reset();
    g_state.mouseButtonListener.reset();
    g_state.windowActiveListener.reset();
}

#include "BarPassElement.hpp"
#include <algorithm>
#include <hyprland/src/render/OpenGL.hpp>
#include <hyprland/src/render/Renderer.hpp>
#include "barDeco.hpp"

using namespace Render::GL;

CBarPassElement::CBarPassElement(const CBarPassElement::SBarData& data_) : data(data_) {
    ;
}

std::vector<UP<IPassElement>> CBarPassElement::draw(Render::CRenderContext& ctx) {
    data.deco->renderPass(ctx, ctx.m_data.pMonitor.lock(), data.a);
    return {};
}

bool CBarPassElement::needsLiveBlur(Render::CRenderContext&) {
    static auto PENABLEBLURGLOBAL = CConfigValue<Config::BOOL>("decoration:blur:enabled");
    static auto PXRAY             = CConfigValue<Config::BOOL>("decoration:blur:xray");

    CHyprColor  color = data.deco->m_bForcedBarColor.value_or(CHyprColor{static_cast<uint64_t>(g_pGlobalState->config.barColor->value())});
    color.a *= data.a;
    const int  BLURPCT    = std::clamp<int>(g_pGlobalState->config.barBlurPct->value(), 0, 100);
    const bool SHOULDBLUR = g_pGlobalState->config.barBlur->value() && *PENABLEBLURGLOBAL && BLURPCT > 0 && color.a < 1.F;

    return SHOULDBLUR && !*PXRAY;
}

std::optional<CBox> CBarPassElement::boundingBox(Render::CRenderContext& ctx) {
    // Temporary fix: expand the bar bb a bit, otherwise occlusion gets too aggressive.
    return data.deco->assignedBoxGlobal().translate(-ctx.m_data.pMonitor->m_position).expand(10);
}

bool CBarPassElement::needsPrecomputeBlur(Render::CRenderContext&) {
    static auto PENABLEBLURGLOBAL = CConfigValue<Config::BOOL>("decoration:blur:enabled");
    static auto PXRAY             = CConfigValue<Config::BOOL>("decoration:blur:xray");

    CHyprColor  color = data.deco->m_bForcedBarColor.value_or(CHyprColor{static_cast<uint64_t>(g_pGlobalState->config.barColor->value())});
    color.a *= data.a;
    const int  BLURPCT    = std::clamp<int>(g_pGlobalState->config.barBlurPct->value(), 0, 100);
    const bool SHOULDBLUR = g_pGlobalState->config.barBlur->value() && *PENABLEBLURGLOBAL && BLURPCT > 0 && color.a < 1.F;

    return SHOULDBLUR && *PXRAY;
}

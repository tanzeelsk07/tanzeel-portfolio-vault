#include "VfxOverdrawGuard.h"

float FNiagaraBudgetMetrics::EstimateOverdraw(int32 ScreenAreaPx) const
{
    const float ParticleCoverage = static_cast<float>(FMath::Max(0, ActiveParticles)) * (QuadScalePx * QuadScalePx);
    return ParticleCoverage / static_cast<float>(FMath::Max(1, ScreenAreaPx));
}

bool FNiagaraBudgetMetrics::IsOverBudget(int32 ScreenAreaPx, int32 MaxDrawCalls) const
{
    return EstimateOverdraw(ScreenAreaPx) > MaxOverdrawRatio || ActiveDrawCalls > MaxDrawCalls;
}

int32 FNiagaraBudgetMetrics::RecommendedScalabilityTier(int32 ScreenAreaPx) const
{
    const float Ratio = EstimateOverdraw(ScreenAreaPx);
    if (Ratio <= 1.5f)
    {
        return 3;
    }
    if (Ratio <= 2.5f)
    {
        return 2;
    }
    if (Ratio <= 3.5f)
    {
        return 1;
    }
    return 0;
}

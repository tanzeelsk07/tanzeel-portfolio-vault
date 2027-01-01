#include "CoreMinimal.h"

struct FNiagaraBudgetMetrics
{
    int32 ActiveParticles = 0;
    float QuadScalePx = 12.f;
    float EstimateOverdraw(int32 ScreenAreaPx) const
    {
        const float ParticleCoverage = ActiveParticles * (QuadScalePx * QuadScalePx);
        return ParticleCoverage / FMath::Max(1, ScreenAreaPx);
    }
};

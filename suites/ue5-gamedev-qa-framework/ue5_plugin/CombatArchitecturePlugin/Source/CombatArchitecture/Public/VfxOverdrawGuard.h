#pragma once

#include "CoreMinimal.h"
#include "VfxOverdrawGuard.generated.h"

USTRUCT(BlueprintType)
struct FNiagaraBudgetMetrics
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "VFX|Budget")
    int32 ActiveParticles = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "VFX|Budget")
    float QuadScalePx = 12.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "VFX|Budget")
    int32 ActiveDrawCalls = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "VFX|Budget")
    float MaxOverdrawRatio = 3.5f;

    float EstimateOverdraw(int32 ScreenAreaPx) const;
    bool IsOverBudget(int32 ScreenAreaPx, int32 MaxDrawCalls) const;
    int32 RecommendedScalabilityTier(int32 ScreenAreaPx) const;
};

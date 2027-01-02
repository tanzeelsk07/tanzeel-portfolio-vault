#pragma once

#include "CoreMinimal.h"
#include "TwilightRigController.generated.h"

class UDirectionalLightComponent;

USTRUCT(BlueprintType)
struct FTwilightRigParams
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lighting|Twilight", meta = (ClampMin = "1.0", ClampMax = "75.0"))
    float ElevationDeg = 14.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lighting|Twilight", meta = (ClampMin = "2200.0", ClampMax = "9500.0"))
    float TemperatureK = 4200.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lighting|Twilight", meta = (ClampMin = "0.0", ClampMax = "20.0"))
    float IntensityLux = 4.5f;
};

UCLASS(BlueprintType)
class COMBATARCHITECTURE_API UTwilightRigLibrary : public UObject
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Lighting|Twilight")
    static void ApplyTwilightRig(UDirectionalLightComponent* SunLight, const FTwilightRigParams& Params);
};

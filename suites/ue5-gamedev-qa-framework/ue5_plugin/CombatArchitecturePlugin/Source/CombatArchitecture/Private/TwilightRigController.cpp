#include "TwilightRigController.h"
#include "Components/DirectionalLightComponent.h"

void UTwilightRigLibrary::ApplyTwilightRig(
    UDirectionalLightComponent* SunLight,
    const FTwilightRigParams& Params)
{
    if (!IsValid(SunLight))
    {
        return;
    }

    const float ClampedElevation = FMath::Clamp(Params.ElevationDeg, 1.f, 75.f);
    const float ClampedTempK = FMath::Clamp(Params.TemperatureK, 2200.f, 9500.f);
    const float ClampedLux = FMath::Clamp(Params.IntensityLux, 0.f, 20.f);

    SunLight->SetRelativeRotation(FRotator(-ClampedElevation, -35.f, 0.f));
    SunLight->SetUseTemperature(true);
    SunLight->SetTemperature(ClampedTempK);
    SunLight->SetIntensity(ClampedLux);
}

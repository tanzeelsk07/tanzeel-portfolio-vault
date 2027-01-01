#include "CoreMinimal.h"
#include "Components/DirectionalLightComponent.h"

void ApplyTwilightRig(UDirectionalLightComponent* SunLight, float ElevationDeg, float TemperatureK)
{
    if (!SunLight) return;
    SunLight->SetRelativeRotation(FRotator(-FMath::Clamp(ElevationDeg, 1.f, 75.f), -35.f, 0.f));
    SunLight->SetUseTemperature(true);
    SunLight->SetTemperature(FMath::Clamp(TemperatureK, 2200.f, 9500.f));
}

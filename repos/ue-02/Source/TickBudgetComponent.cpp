#include "TickBudgetComponent.h"

UTickBudgetComponent::UTickBudgetComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickInterval = 0.0f;
}

void UTickBudgetComponent::BeginPlay()
{
    Super::BeginPlay();
    // Example default: disable per-frame tick until distance tier demands it
    SetComponentTickInterval(0.05f);
}

void UTickBudgetComponent::ApplyDistanceTickTier(float DistanceToCameraCm)
{
    if (DistanceToCameraCm <= NearCm)
    {
        SetComponentTickInterval(0.0f);   // 60 Hz hero/combat tier
    }
    else if (DistanceToCameraCm <= MidCm)
    {
        SetComponentTickInterval(0.066f); // ~15 Hz mid-range
    }
    else
    {
        SetComponentTickInterval(0.25f);  // 4 Hz background AI/props
    }
}

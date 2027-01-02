#include "TickBudgetComponent.h"

UTickBudgetComponent::UTickBudgetComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickInterval = 0.05f;
}

void UTickBudgetComponent::BeginPlay()
{
    Super::BeginPlay();
    SetComponentTickInterval(0.05f);
    ActiveTier = ETickDistanceTier::MidRange;
}

ETickDistanceTier UTickBudgetComponent::ApplyDistanceTickTier(float DistanceToCameraCm)
{
    if (DistanceToCameraCm <= NearCm)
    {
        SetComponentTickEnabled(true);
        SetComponentTickInterval(0.0f);
        ActiveTier = ETickDistanceTier::NearCombat;
    }
    else if (DistanceToCameraCm <= MidCm)
    {
        SetComponentTickEnabled(true);
        SetComponentTickInterval(0.066f);
        ActiveTier = ETickDistanceTier::MidRange;
    }
    else if (DistanceToCameraCm <= DormantCm)
    {
        SetComponentTickEnabled(true);
        SetComponentTickInterval(0.25f);
        ActiveTier = ETickDistanceTier::Background;
    }
    else
    {
        SetComponentTickEnabled(false);
        SetComponentTickInterval(0.5f);
        ActiveTier = ETickDistanceTier::Dormant;
    }
    return ActiveTier;
}

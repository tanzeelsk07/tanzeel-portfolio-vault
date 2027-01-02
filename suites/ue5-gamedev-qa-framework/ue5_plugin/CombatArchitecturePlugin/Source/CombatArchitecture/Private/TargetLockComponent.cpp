#include "TargetLockComponent.h"
#include "GameFramework/Actor.h"

UTargetLockComponent::UTargetLockComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}

bool UTargetLockComponent::SetLockTarget(AActor* CandidateTarget)
{
    const AActor* Owner = GetOwner();
    if (!Owner || !IsValid(CandidateTarget) || CandidateTarget == Owner)
    {
        return false;
    }

    const float DistSq = FVector::DistSquared(Owner->GetActorLocation(), CandidateTarget->GetActorLocation());
    if (DistSq > FMath::Square(MaxLockRangeCm))
    {
        return false;
    }

    CurrentTarget = CandidateTarget;
    OnLockTargetChanged.Broadcast(CandidateTarget);
    return true;
}

void UTargetLockComponent::ClearLockTarget()
{
    CurrentTarget.Reset();
    OnLockTargetChanged.Broadcast(nullptr);
}

bool UTargetLockComponent::TryReadTargetLocation(FVector& OutLocation) const
{
    if (const AActor* SafeTarget = CurrentTarget.Get())
    {
        OutLocation = SafeTarget->GetActorLocation();
        return true;
    }
    return false;
}

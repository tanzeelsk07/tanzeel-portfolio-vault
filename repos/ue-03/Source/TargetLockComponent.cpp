#include "TargetLockComponent.h"

bool UTargetLockComponent::TryReadTargetLocation(FVector& OutLocation) const
{
    // IsValid() inside Get() safely rejects destroyed or pending-kill actors
    if (const AActor* SafeTarget = CurrentTarget.Get())
    {
        OutLocation = SafeTarget->GetActorLocation();
        return true;
    }
    return false;
}

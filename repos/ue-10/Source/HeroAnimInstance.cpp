#include "HeroAnimInstance.h"

void UHeroAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
    Super::NativeUpdateAnimation(DeltaSeconds);
    // GameThread ONLY: safely touch UObject/APawn pointers and cache POD values
    if (const APawn* Pawn = TryGetPawnOwner())
    {
        CachedVelocity = Pawn->GetVelocity();
    }
}

void UHeroAnimInstance::NativeThreadSafeUpdateAnimation(float DeltaSeconds)
{
    Super::NativeThreadSafeUpdateAnimation(DeltaSeconds);
    // Worker thread: operate exclusively on cached plain-old-data fields
    GroundSpeed = CachedVelocity.Size2D();
    bIsMoving = GroundSpeed > 3.0f;
}

#include "HeroAnimInstance.h"
#include "GameFramework/Pawn.h"

void UHeroAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
    Super::NativeUpdateAnimation(DeltaSeconds);
    // GameThread only: read UObject pointers and cache POD state for worker evaluation.
    if (const APawn* Pawn = TryGetPawnOwner())
    {
        CachedVelocity = Pawn->GetVelocity();
    }
    else
    {
        CachedVelocity = FVector::ZeroVector;
    }
}

void UHeroAnimInstance::NativeThreadSafeUpdateAnimation(float DeltaSeconds)
{
    Super::NativeThreadSafeUpdateAnimation(DeltaSeconds);
    // Worker thread safe: operate strictly on cached POD values.
    const float PrevSpeed = GroundSpeed;
    GroundSpeed = static_cast<float>(CachedVelocity.Size2D());
    bIsMoving = GroundSpeed > 3.0f;
    bIsAccelerating = (GroundSpeed - PrevSpeed) > 10.0f;
}

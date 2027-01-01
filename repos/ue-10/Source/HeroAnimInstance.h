#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "HeroAnimInstance.generated.h"

UCLASS()
class UHeroAnimInstance : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual void NativeUpdateAnimation(float DeltaSeconds) override;
    virtual void NativeThreadSafeUpdateAnimation(float DeltaSeconds) override;

protected:
    FVector CachedVelocity = FVector::ZeroVector;
    UPROPERTY(BlueprintReadOnly, Category="Anim|Example") float GroundSpeed = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Anim|Example") bool bIsMoving = false;
};

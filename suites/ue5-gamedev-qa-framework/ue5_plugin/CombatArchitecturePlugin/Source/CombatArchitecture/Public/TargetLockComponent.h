#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TargetLockComponent.generated.h"

class UNiagaraSystem;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnLockTargetChanged, AActor*, NewTarget);

UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class COMBATARCHITECTURE_API UTargetLockComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UTargetLockComponent();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Lock")
    TObjectPtr<UNiagaraSystem> LockReticleFX = nullptr;

    UPROPERTY(BlueprintAssignable, Category = "Combat|Lock")
    FOnLockTargetChanged OnLockTargetChanged;

    UFUNCTION(BlueprintCallable, Category = "Combat|Lock")
    bool SetLockTarget(AActor* CandidateTarget);

    UFUNCTION(BlueprintCallable, Category = "Combat|Lock")
    void ClearLockTarget();

    UFUNCTION(BlueprintCallable, Category = "Combat|Lock")
    bool TryReadTargetLocation(FVector& OutLocation) const;

private:
    UPROPERTY(Transient)
    TWeakObjectPtr<AActor> CurrentTarget;

    UPROPERTY(EditDefaultsOnly, Category = "Combat|Lock", meta = (ClampMin = "100.0"))
    float MaxLockRangeCm = 2800.f;
};

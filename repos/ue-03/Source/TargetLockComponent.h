#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TargetLockComponent.generated.h"

UCLASS(ClassGroup=(Combat), meta=(BlueprintSpawnableComponent))
class UTargetLockComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    // Owned asset reference: tracked by GC and supports UE5 lazy editor loading
    UPROPERTY(EditDefaultsOnly, Category="Lock|Example")
    TObjectPtr<UNiagaraSystem> LockReticleFX = nullptr;

    // Non-owning actor reference: NEVER use raw AActor* without UPROPERTY or weak ptr
    TWeakObjectPtr<AActor> CurrentTarget;

    UFUNCTION(BlueprintCallable, Category="Lock|Example")
    bool TryReadTargetLocation(FVector& OutLocation) const;
};

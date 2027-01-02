#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "StaminaRegenComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnStaminaChanged, float, Current, float, Max);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnStaminaExhausted);

UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class COMBATARCHITECTURE_API UStaminaRegenComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UStaminaRegenComponent();

    UPROPERTY(BlueprintAssignable, Category = "Combat|Stamina")
    FOnStaminaChanged OnStaminaChanged;

    UPROPERTY(BlueprintAssignable, Category = "Combat|Stamina")
    FOnStaminaExhausted OnStaminaExhausted;

    UFUNCTION(BlueprintCallable, Category = "Combat|Stamina")
    bool ConsumeStamina(float Amount);

    UFUNCTION(BlueprintPure, Category = "Combat|Stamina")
    float GetStaminaNormalized() const;

protected:
    UPROPERTY(EditDefaultsOnly, Category = "Combat|Stamina", meta = (ClampMin = "1.0"))
    float MaxStamina = 100.f;

    UPROPERTY(EditDefaultsOnly, Category = "Combat|Stamina", meta = (ClampMin = "0.1"))
    float RegenPerStep = 4.f;

    UPROPERTY(EditDefaultsOnly, Category = "Combat|Stamina", meta = (ClampMin = "0.05"))
    float RegenIntervalSec = 0.1f;

    UPROPERTY(EditDefaultsOnly, Category = "Combat|Stamina", meta = (ClampMin = "0.0"))
    float RegenDelaySec = 0.8f;

    UPROPERTY(VisibleInstanceOnly, Category = "Combat|Stamina")
    float CurrentStamina = 100.f;

    FTimerHandle RegenTimer;
    void TickRegenStep();
};

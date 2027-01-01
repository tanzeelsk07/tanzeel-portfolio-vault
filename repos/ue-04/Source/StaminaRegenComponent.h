#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "StaminaRegenComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnStaminaChanged, float, Current, float, Max);

UCLASS(ClassGroup=(Combat), meta=(BlueprintSpawnableComponent))
class UStaminaRegenComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UStaminaRegenComponent();

    UPROPERTY(BlueprintAssignable, Category="Stamina|Example")
    FOnStaminaChanged OnStaminaChanged;

    UFUNCTION(BlueprintCallable, Category="Stamina|Example")
    bool ConsumeStamina(float Amount);

protected:
    UPROPERTY(EditDefaultsOnly, Category="Stamina|Example")
    float MaxStamina = 100.f;

    float CurrentStamina = 100.f;
    FTimerHandle RegenTimer;
    void TickRegenStep();
};

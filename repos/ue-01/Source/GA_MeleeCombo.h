#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "GA_MeleeCombo.generated.h"

UCLASS()
class UGA_MeleeCombo : public UGameplayAbility
{
    GENERATED_BODY()
public:
    UGA_MeleeCombo();

    virtual void ActivateAbility(
        const FGameplayAbilitySpecHandle Handle,
        const FGameplayAbilityActorInfo* ActorInfo,
        const FGameplayAbilityActivationInfo ActivationInfo,
        const FGameplayEventData* TriggerEventData) override;

protected:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Combo|Example")
    TArray<TObjectPtr<UAnimMontage>> ComboMontages;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Combo|Example")
    float ComboResetSeconds = 0.75f;

    UPROPERTY(Transient)
    int32 ComboIndex = 0;

    UFUNCTION()
    void OnMontageCompleted();

    UFUNCTION()
    void OnMontageCancelled();
};

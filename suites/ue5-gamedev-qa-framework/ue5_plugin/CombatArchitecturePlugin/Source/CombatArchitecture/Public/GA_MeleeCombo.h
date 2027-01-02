#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "GA_MeleeCombo.generated.h"

class UAnimMontage;

UCLASS(Blueprintable)
class COMBATARCHITECTURE_API UGA_MeleeCombo : public UGameplayAbility
{
    GENERATED_BODY()

public:
    UGA_MeleeCombo();

    virtual void ActivateAbility(
        const FGameplayAbilitySpecHandle Handle,
        const FGameplayAbilityActorInfo* ActorInfo,
        const FGameplayAbilityActivationInfo ActivationInfo,
        const FGameplayEventData* TriggerEventData) override;

    virtual void CancelAbility(
        const FGameplayAbilitySpecHandle Handle,
        const FGameplayAbilityActorInfo* ActorInfo,
        const FGameplayAbilityActivationInfo ActivationInfo,
        bool bReplicateCancelAbility) override;

    UFUNCTION(BlueprintPure, Category = "Combat|Combo")
    int32 GetCurrentComboIndex() const { return ComboIndex; }

protected:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Combo")
    TArray<TObjectPtr<UAnimMontage>> ComboMontages;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Combo", meta = (ClampMin = "0.1"))
    float ComboResetSeconds = 0.75f;

    UPROPERTY(Transient)
    int32 ComboIndex = 0;

    UPROPERTY(Transient)
    double LastActivationSec = -10.0;

    UFUNCTION()
    void OnMontageCompleted();

    UFUNCTION()
    void OnMontageCancelled();
};

#include "GA_MeleeCombo.h"
#include "AbilitySystemComponent.h"
#include "Abilities/Tasks/AbilityTask_PlayMontageAndWait.h"

UGA_MeleeCombo::UGA_MeleeCombo()
{
    InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
    NetExecutionPolicy = EGameplayAbilityNetExecutionPolicy::LocalPredicted;
}

void UGA_MeleeCombo::ActivateAbility(
    const FGameplayAbilitySpecHandle Handle,
    const FGameplayAbilityActorInfo* ActorInfo,
    const FGameplayAbilityActivationInfo ActivationInfo,
    const FGameplayEventData* TriggerEventData)
{
    UAbilitySystemComponent* ASC = ActorInfo ? ActorInfo->AbilitySystemComponent.Get() : nullptr;
    if (!ASC || !ComboMontages.IsValidIndex(ComboIndex) || !CommitAbility(Handle, ActorInfo, ActivationInfo))
    {
        EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
        return;
    }

    // FIX: Always scope prediction key before client-side montage play & server RPC
    FScopedPredictionWindow PredictionWindow(ASC, IsPredictingClient());
    UAnimMontage* Montage = ComboMontages[ComboIndex];
    ComboIndex = (ComboIndex + 1) % ComboMontages.Num();

    UAbilityTask_PlayMontageAndWait* Task =
        UAbilityTask_PlayMontageAndWait::CreatePlayMontageAndWaitProxy(this, NAME_None, Montage);
    if (!Task)
    {
        EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
        return;
    }

    Task->OnCompleted.AddDynamic(this, &UGA_MeleeCombo::OnMontageCompleted);
    Task->OnCancelled.AddDynamic(this, &UGA_MeleeCombo::OnMontageCancelled);
    Task->OnInterrupted.AddDynamic(this, &UGA_MeleeCombo::OnMontageCancelled);
    Task->ReadyForActivation();
}

void UGA_MeleeCombo::OnMontageCompleted()
{
    EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
}

void UGA_MeleeCombo::OnMontageCancelled()
{
    ComboIndex = 0;
    EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, true);
}

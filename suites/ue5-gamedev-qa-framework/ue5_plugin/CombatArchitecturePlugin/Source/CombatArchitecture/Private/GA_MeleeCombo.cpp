#include "GA_MeleeCombo.h"
#include "AbilitySystemComponent.h"
#include "Abilities/Tasks/AbilityTask_PlayMontageAndWait.h"
#include "Engine/World.h"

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
    if (!ASC || ComboMontages.Num() == 0)
    {
        EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
        return;
    }

    const UWorld* World = ASC->GetWorld();
    const double NowSec = World ? World->GetTimeSeconds() : 0.0;
    if ((NowSec - LastActivationSec) > ComboResetSeconds)
    {
        ComboIndex = 0;
    }

    if (!ComboMontages.IsValidIndex(ComboIndex) || !CommitAbility(Handle, ActorInfo, ActivationInfo))
    {
        EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
        return;
    }

    FScopedPredictionWindow PredictionWindow(ASC, IsPredictingClient());
    UAnimMontage* Montage = ComboMontages[ComboIndex];
    if (!Montage)
    {
        EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
        return;
    }

    LastActivationSec = NowSec;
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

void UGA_MeleeCombo::CancelAbility(
    const FGameplayAbilitySpecHandle Handle,
    const FGameplayAbilityActorInfo* ActorInfo,
    const FGameplayAbilityActivationInfo ActivationInfo,
    bool bReplicateCancelAbility)
{
    ComboIndex = 0;
    Super::CancelAbility(Handle, ActorInfo, ActivationInfo, bReplicateCancelAbility);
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

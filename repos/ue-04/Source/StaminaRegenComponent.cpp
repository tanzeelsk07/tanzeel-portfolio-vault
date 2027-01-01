#include "StaminaRegenComponent.h"
#include "TimerManager.h"

UStaminaRegenComponent::UStaminaRegenComponent()
{
    // Zero per-frame Event Tick cost
    PrimaryComponentTick.bCanEverTick = false;
}

bool UStaminaRegenComponent::ConsumeStamina(float Amount)
{
    if (Amount <= 0.f || CurrentStamina < Amount) return false;
    CurrentStamina = FMath::Clamp(CurrentStamina - Amount, 0.f, MaxStamina);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);

    if (UWorld* World = GetWorld())
    {
        World->GetTimerManager().SetTimer(RegenTimer, this, &UStaminaRegenComponent::TickRegenStep, 0.1f, true, 0.8f);
    }
    return true;
}

void UStaminaRegenComponent::TickRegenStep()
{
    CurrentStamina = FMath::Min(MaxStamina, CurrentStamina + 4.f);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
    if (CurrentStamina >= MaxStamina && GetWorld())
    {
        GetWorld()->GetTimerManager().ClearTimer(RegenTimer);
    }
}

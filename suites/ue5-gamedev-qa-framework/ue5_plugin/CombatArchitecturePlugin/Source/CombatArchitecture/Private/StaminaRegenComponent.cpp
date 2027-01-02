#include "StaminaRegenComponent.h"
#include "Engine/World.h"
#include "TimerManager.h"

UStaminaRegenComponent::UStaminaRegenComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}

bool UStaminaRegenComponent::ConsumeStamina(float Amount)
{
    if (Amount <= 0.f || CurrentStamina < Amount)
    {
        return false;
    }

    CurrentStamina = FMath::Clamp(CurrentStamina - Amount, 0.f, MaxStamina);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
    if (CurrentStamina <= KINDA_SMALL_NUMBER)
    {
        OnStaminaExhausted.Broadcast();
    }

    if (UWorld* World = GetWorld())
    {
        World->GetTimerManager().SetTimer(
            RegenTimer,
            this,
            &UStaminaRegenComponent::TickRegenStep,
            RegenIntervalSec,
            true,
            RegenDelaySec);
    }
    return true;
}

float UStaminaRegenComponent::GetStaminaNormalized() const
{
    return MaxStamina > KINDA_SMALL_NUMBER ? (CurrentStamina / MaxStamina) : 0.f;
}

void UStaminaRegenComponent::TickRegenStep()
{
    CurrentStamina = FMath::Min(MaxStamina, CurrentStamina + RegenPerStep);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
    if (CurrentStamina >= MaxStamina && GetWorld())
    {
        GetWorld()->GetTimerManager().ClearTimer(RegenTimer);
    }
}

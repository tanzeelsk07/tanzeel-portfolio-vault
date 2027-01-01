#include "CombatNetState.h"
#include "Net/UnrealNetwork.h"

void ACombatHeroNet::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    // Replicate compact struct on change only rather than reliable RPC every frame
    DOREPLIFETIME(ACombatHeroNet, CombatSnapshot);
}

void ACombatHeroNet::OnRep_CombatSnapshot()
{
    // Drive cosmetic HUD/VFX updates locally upon state change
}

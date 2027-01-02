#include "CombatNetState.h"
#include "Net/UnrealNetwork.h"

ACombatHeroNet::ACombatHeroNet()
{
    PrimaryActorTick.bCanEverTick = false;
    bReplicates = true;
}

void ACombatHeroNet::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ACombatHeroNet, CombatSnapshot);
}

void ACombatHeroNet::OnRep_CombatSnapshot()
{
    // Drive local cosmetic HUD, montage state, and VFX triggers from quantized snapshot delta.
}

bool ACombatHeroNet::Server_RequestComboStep_Validate(uint8 RequestedStage, uint16 ClientSequence)
{
    if (RequestedStage > MaxComboStage)
    {
        return false;
    }
    return ClientSequence != 0;
}

void ACombatHeroNet::Server_RequestComboStep_Implementation(uint8 RequestedStage, uint16 ClientSequence)
{
    if (!HasAuthority() || ClientSequence <= LastAcceptedSequence)
    {
        return;
    }

    LastAcceptedSequence = ClientSequence;
    CombatSnapshot.ComboStage = RequestedStage;
    CombatSnapshot.SequenceId = ClientSequence;
    ForceNetUpdate();
}

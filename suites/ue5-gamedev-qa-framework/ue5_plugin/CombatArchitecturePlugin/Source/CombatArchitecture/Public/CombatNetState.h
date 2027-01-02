#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CombatNetState.generated.h"

USTRUCT(BlueprintType)
struct FCompactCombatSnapshot
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Net")
    uint8 ComboStage = 0;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Net")
    uint8 bIsBlocking = 0;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Net")
    uint16 QuantizedHealth = 1000;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Net")
    uint16 SequenceId = 0;
};

UCLASS()
class COMBATARCHITECTURE_API ACombatHeroNet : public AActor
{
    GENERATED_BODY()

public:
    ACombatHeroNet();

    UPROPERTY(ReplicatedUsing = OnRep_CombatSnapshot, BlueprintReadOnly, Category = "Combat|Net")
    FCompactCombatSnapshot CombatSnapshot;

    UFUNCTION()
    void OnRep_CombatSnapshot();

    UFUNCTION(Server, Reliable, WithValidation)
    void Server_RequestComboStep(uint8 RequestedStage, uint16 ClientSequence);

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
    UPROPERTY(EditDefaultsOnly, Category = "Combat|Net")
    uint8 MaxComboStage = 4;

    uint16 LastAcceptedSequence = 0;
};

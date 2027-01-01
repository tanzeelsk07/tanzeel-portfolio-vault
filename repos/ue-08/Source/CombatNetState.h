#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CombatNetState.generated.h"

USTRUCT(BlueprintType)
struct FCompactCombatSnapshot
{
    GENERATED_BODY()
    UPROPERTY() uint8 ComboStage = 0;
    UPROPERTY() uint8 bIsBlocking = 0;
    UPROPERTY() uint16 QuantizedHealth = 1000;
};

UCLASS()
class ACombatHeroNet : public AActor
{
    GENERATED_BODY()
public:
    UPROPERTY(ReplicatedUsing=OnRep_CombatSnapshot)
    FCompactCombatSnapshot CombatSnapshot;

    UFUNCTION()
    void OnRep_CombatSnapshot();

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

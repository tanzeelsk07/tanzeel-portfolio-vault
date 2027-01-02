#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TickBudgetComponent.generated.h"

UENUM(BlueprintType)
enum class ETickDistanceTier : uint8
{
    NearCombat = 0,
    MidRange = 1,
    Background = 2,
    Dormant = 3
};

UCLASS(ClassGroup = (Performance), meta = (BlueprintSpawnableComponent))
class COMBATARCHITECTURE_API UTickBudgetComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UTickBudgetComponent();

    virtual void BeginPlay() override;

    UFUNCTION(BlueprintCallable, Category = "Performance|TickBudget")
    ETickDistanceTier ApplyDistanceTickTier(float DistanceToCameraCm);

    UFUNCTION(BlueprintPure, Category = "Performance|TickBudget")
    ETickDistanceTier GetActiveTier() const { return ActiveTier; }

private:
    UPROPERTY(EditDefaultsOnly, Category = "Performance|TickBudget", meta = (ClampMin = "100.0"))
    float NearCm = 1200.f;

    UPROPERTY(EditDefaultsOnly, Category = "Performance|TickBudget", meta = (ClampMin = "500.0"))
    float MidCm = 3500.f;

    UPROPERTY(EditDefaultsOnly, Category = "Performance|TickBudget", meta = (ClampMin = "1000.0"))
    float DormantCm = 7500.f;

    UPROPERTY(VisibleInstanceOnly, Category = "Performance|TickBudget")
    ETickDistanceTier ActiveTier = ETickDistanceTier::MidRange;
};

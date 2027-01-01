#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TickBudgetComponent.generated.h"

UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class UTickBudgetComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UTickBudgetComponent();
    virtual void BeginPlay() override;

    UFUNCTION(BlueprintCallable, Category="Perf|Example")
    void ApplyDistanceTickTier(float DistanceToCameraCm);

private:
    UPROPERTY(EditDefaultsOnly, Category="Perf|Example")
    float NearCm = 1200.f;

    UPROPERTY(EditDefaultsOnly, Category="Perf|Example")
    float MidCm = 3500.f;
};

#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "CombatInputBuffer.generated.h"

USTRUCT(BlueprintType)
struct FBufferedAction
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Input")
    FGameplayTag ActionTag;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Input")
    double TimestampSec = 0.0;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Input")
    int32 Priority = 0;
};

UCLASS(BlueprintType)
class COMBATARCHITECTURE_API UCombatInputBuffer : public UObject
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Combat|Input")
    void QueueAction(FGameplayTag Action, double NowSec, int32 Priority = 0);

    UFUNCTION(BlueprintCallable, Category = "Combat|Input")
    bool ConsumeValidAction(double NowSec, FGameplayTag& OutAction);

    UFUNCTION(BlueprintPure, Category = "Combat|Input")
    bool CanCoyoteJump(double LastGroundedSec, double NowSec) const;

    UFUNCTION(BlueprintCallable, Category = "Combat|Input")
    void ClearBuffer();

    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "Combat|Input", meta = (ClampMin = "0.02"))
    float BufferWindowSec = 0.15f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "Combat|Input", meta = (ClampMin = "0.02"))
    float CoyoteWindowSec = 0.11f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "Combat|Input", meta = (ClampMin = "1", ClampMax = "32"))
    int32 MaxQueueDepth = 8;

private:
    UPROPERTY(Transient)
    TArray<FBufferedAction> Queue;
};

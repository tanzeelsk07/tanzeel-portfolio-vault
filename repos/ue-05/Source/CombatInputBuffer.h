#pragma once
#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "CombatInputBuffer.generated.h"

USTRUCT(BlueprintType)
struct FBufferedAction
{
    GENERATED_BODY()
    UPROPERTY() FGameplayTag ActionTag;
    UPROPERTY() double TimestampSec = 0.0;
};

UCLASS()
class UCombatInputBuffer : public UObject
{
    GENERATED_BODY()
public:
    void QueueAction(FGameplayTag Action, double NowSec);
    bool ConsumeValidAction(double NowSec, FGameplayTag& OutAction);
    bool CanCoyoteJump(double LastGroundedSec, double NowSec) const;

    float BufferWindowSec = 0.15f;
    float CoyoteWindowSec = 0.11f;

private:
    TArray<FBufferedAction> Queue;
};

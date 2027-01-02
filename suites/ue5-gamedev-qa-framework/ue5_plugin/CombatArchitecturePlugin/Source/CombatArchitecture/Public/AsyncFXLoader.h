#pragma once

#include "CoreMinimal.h"
#include "Engine/StreamableManager.h"
#include "AsyncFXLoader.generated.h"

class UNiagaraSystem;

UCLASS(BlueprintType)
class COMBATARCHITECTURE_API UAsyncFXLoader : public UObject
{
    GENERATED_BODY()

public:
    void RequestSlashFX(TSoftObjectPtr<UNiagaraSystem> SoftFX, TFunction<void(UNiagaraSystem*)> OnReady);
    void CancelActiveLoads();

private:
    FStreamableManager StreamableManager;
    TSharedPtr<FStreamableHandle> ActiveHandle;
};

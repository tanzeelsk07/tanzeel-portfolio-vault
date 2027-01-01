#pragma once
#include "CoreMinimal.h"
#include "Engine/StreamableManager.h"
#include "AsyncFXLoader.generated.h"

class UNiagaraSystem;

UCLASS()
class UAsyncFXLoader : public UObject
{
    GENERATED_BODY()
public:
    void RequestSlashFX(TSoftObjectPtr<UNiagaraSystem> SoftFX, TFunction<void(UNiagaraSystem*)> OnReady);

private:
    FStreamableManager StreamableManager;
    TSharedPtr<FStreamableHandle> ActiveHandle;
};

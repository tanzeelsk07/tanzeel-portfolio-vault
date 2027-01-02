#include "AsyncFXLoader.h"
#include "NiagaraSystem.h"

void UAsyncFXLoader::RequestSlashFX(
    TSoftObjectPtr<UNiagaraSystem> SoftFX,
    TFunction<void(UNiagaraSystem*)> OnReady)
{
    if (UNiagaraSystem* Cached = SoftFX.Get())
    {
        OnReady(Cached);
        return;
    }

    const FSoftObjectPath Path = SoftFX.ToSoftObjectPath();
    if (!Path.IsValid())
    {
        return;
    }

    ActiveHandle = StreamableManager.RequestAsyncLoad(
        Path,
        FStreamableDelegate::CreateWeakLambda(this, [SoftFX, OnReady]()
        {
            if (UNiagaraSystem* Loaded = SoftFX.Get())
            {
                OnReady(Loaded);
            }
        }));
}

void UAsyncFXLoader::CancelActiveLoads()
{
    if (ActiveHandle.IsValid())
    {
        ActiveHandle->CancelHandle();
        ActiveHandle.Reset();
    }
}

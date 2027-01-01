# EXAMPLE static grounding map for UE5 API verification
KNOWN_HALLUCINATIONS = {
    "UActorComponent::SetAutoGCProtected": "Invented API — use UPROPERTY() reflection instead",
    "UNiagaraComponent::PrewarmGPUNow": "Invented API — configure warmup in Niagara System",
    "APawn::GetVelocitySafeAsync": "Invented API — cache FVector on GameThread",
}

def scan_apis(code: str) -> list:
    return [{"api": k, "reason": v} for k, v in KNOWN_HALLUCINATIONS.items() if k in code]

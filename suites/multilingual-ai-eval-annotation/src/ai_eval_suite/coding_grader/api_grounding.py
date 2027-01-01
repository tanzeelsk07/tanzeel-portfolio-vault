"""Hallucinated API scanner migrated and expanded from legacy ai-04/api_grounding.py."""

from __future__ import annotations

KNOWN_HALLUCINATED_APIS: dict[str, str] = {
    # Unreal Engine 5 invented APIs (migrated from ai-04)
    "UActorComponent::SetAutoGCProtected": "Invented UE5 API — use UPROPERTY() reflection instead.",
    "UNiagaraComponent::PrewarmGPUNow": "Invented UE5 API — configure warmup time in the Niagara System asset.",
    "APawn::GetVelocitySafeAsync": "Invented UE5 API — cache FVector on GameThread inside NativeUpdateAnimation.",
    "UAnimInstance::LockBonesForThread": "Invented UE5 API — read proxies safely in NativeThreadSafeUpdateAnimation.",
    # Python invented / confused stdlib APIs
    "json.safe_loads": "Invented Python API — use json.loads() wrapped in try/except json.JSONDecodeError.",
    "asyncio.run_sync": "Invented stdlib API — use asyncio.run() for top-level coroutines.",
    "pathlib.Path.read_json": "Invented pathlib method — use json.loads(path.read_text(encoding='utf-8')).",
    "dict.try_get": "Invented Python dict method — use dict.get(key, default).",
    "list.push": "JavaScript API hallucinated in Python — use list.append().",
}


def scan_hallucinated_apis(code: str) -> list[dict[str, str]]:
    return [
        {"api": symbol, "reason": reason}
        for symbol, reason in KNOWN_HALLUCINATED_APIS.items()
        if symbol in code
    ]

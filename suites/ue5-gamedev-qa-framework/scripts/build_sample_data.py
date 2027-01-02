"""Build lightweight committed sample & benchmark fixtures strictly under 1 MB."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ue5_qa.generator import generate_frames  # noqa: E402
from ue5_qa.schemas import FrameSample  # noqa: E402


def _write_csv(path: Path, frames: list[FrameSample]) -> None:
    fields = list(FrameSample.model_fields.keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for frame in frames:
            writer.writerow(frame.model_dump())


def _build_rubric_corpus() -> list[dict[str, object]]:
    """Curated realistic C++ & Verse snippets including comments, macros, guards, and subtle misses."""
    return [
        # --- Clean C++ (expected PASS, 0 defects) ---
        {
            "id": "cpp-clean-01",
            "language": "cpp",
            "expected_defect": False,
            "note": "Clean UPROPERTY TObjectPtr and TWeakObjectPtr member declarations",
            "code": (
                "UCLASS()\nclass UCombatRig : public UActorComponent {\n"
                "    GENERATED_BODY()\npublic:\n"
                "    UPROPERTY(EditDefaultsOnly)\n    TObjectPtr<UNiagaraSystem> HitFX = nullptr;\n"
                "    TWeakObjectPtr<AActor> LockedTarget;\n};\n"
            ),
        },
        {
            "id": "cpp-clean-02",
            "language": "cpp",
            "expected_defect": False,
            "note": "Comment mentions LoadSynchronous() and raw AActor* — must NOT trigger false positive",
            "code": (
                "void ULoader::Run()\n{\n"
                "    // Avoid LoadSynchronous() on hot paths; replaced with RequestAsyncLoad.\n"
                "    /* Legacy field was: AActor* RawOwner; */\n"
                "    const FString Msg = TEXT(\"Never call StaticLoadObject() mid-frame\");\n"
                "    FStreamableManager Mgr;\n}\n"
            ),
        },
        {
            "id": "cpp-clean-03",
            "language": "cpp",
            "expected_defect": False,
            "note": "Tick enabled WITH explicit non-zero TickInterval",
            "code": (
                "UEnemySensor::UEnemySensor()\n{\n"
                "    PrimaryComponentTick.bCanEverTick = true;\n"
                "    PrimaryComponentTick.TickInterval = 0.1f;\n}\n"
            ),
        },
        {
            "id": "cpp-clean-04",
            "language": "cpp",
            "expected_defect": False,
            "note": "Editor-only LoadSynchronous guarded by #if WITH_EDITOR",
            "code": (
                "void UAssetTool::Preview()\n{\n#if WITH_EDITOR\n"
                "    UStaticMesh* M = MeshRef.LoadSynchronous();\n#endif\n}\n"
            ),
        },
        {
            "id": "cpp-clean-05",
            "language": "cpp",
            "expected_defect": False,
            "note": "Validated Server RPC with _Validate and HasAuthority()",
            "code": (
                "UCLASS()\nclass ANetHero : public AActor {\n    GENERATED_BODY()\n"
                "    UFUNCTION(Server, Reliable, WithValidation)\n"
                "    void Server_Dash(FVector Dir);\n};\n"
                "bool ANetHero::Server_Dash_Validate(FVector Dir) { return !Dir.ContainsNaN(); }\n"
                "void ANetHero::Server_Dash_Implementation(FVector Dir) { if (!HasAuthority()) return; }\n"
            ),
        },
        {
            "id": "cpp-clean-06",
            "language": "cpp",
            "expected_defect": False,
            "note": "Thread-safe anim instance touching cached POD only",
            "code": (
                "void UHeroAnim::NativeUpdateAnimation(float Dt) {\n"
                "    if (const APawn* P = TryGetPawnOwner()) { CachedVel = P->GetVelocity(); }\n}\n"
                "void UHeroAnim::NativeThreadSafeUpdateAnimation(float Dt) {\n"
                "    Speed = CachedVel.Size2D();\n}\n"
            ),
        },
        # --- Tricky C++ Clean Edge Case (intentional macro spacing nuance) ---
        {
            "id": "cpp-edge-01",
            "language": "cpp",
            "expected_defect": False,
            "note": "Multi-line UPROPERTY macro spanning 4 lines above member pointer",
            "code": (
                "UCLASS()\nclass UFarProp : public UObject {\n    GENERATED_BODY()\n"
                "    UPROPERTY(\n        EditAnywhere,\n        BlueprintReadOnly,\n        Category=\"FX\")\n"
                "    UNiagaraSystem* OwnedFX = nullptr;\n};\n"
            ),
        },
        # --- Defective C++ (expected defect) ---
        {
            "id": "cpp-bad-01",
            "language": "cpp",
            "expected_defect": True,
            "note": "Raw AActor* class field missing UPROPERTY/TWeakObjectPtr",
            "code": (
                "UCLASS()\nclass ULockOn : public UActorComponent {\n"
                "    GENERATED_BODY()\n    AActor* RawTarget = nullptr;\n};\n"
            ),
        },
        {
            "id": "cpp-bad-02",
            "language": "cpp",
            "expected_defect": True,
            "note": "bCanEverTick = true with TickInterval = 0.0f",
            "code": (
                "UHeavyActor::UHeavyActor()\n{\n"
                "    PrimaryActorTick.bCanEverTick = true;\n"
                "    PrimaryActorTick.TickInterval = 0.0f;\n}\n"
            ),
        },
        {
            "id": "cpp-bad-03",
            "language": "cpp",
            "expected_defect": True,
            "note": "Unsafe TryGetPawnOwner() inside NativeThreadSafeUpdateAnimation",
            "code": (
                "void UBadAnim::NativeThreadSafeUpdateAnimation(float Dt)\n{\n"
                "    APawn* P = TryGetPawnOwner();\n"
                "    if (P) { Speed = P->GetVelocity().Size2D(); }\n}\n"
            ),
        },
        {
            "id": "cpp-bad-04",
            "language": "cpp",
            "expected_defect": True,
            "note": "Server RPC missing WithValidation",
            "code": (
                "UCLASS()\nclass ANetBad : public AActor {\n    GENERATED_BODY()\n"
                "    UFUNCTION(Server, Reliable)\n    void Server_DealDamage(float Amount);\n};\n"
            ),
        },
        {
            "id": "cpp-bad-05",
            "language": "cpp",
            "expected_defect": True,
            "note": "Server RPC has WithValidation but omits HasAuthority() check",
            "code": (
                "UCLASS()\nclass ANetNoAuth : public AActor {\n    GENERATED_BODY()\n"
                "    UFUNCTION(Server, Reliable, WithValidation)\n    void Server_Heal(float Amt);\n};\n"
                "bool ANetNoAuth::Server_Heal_Validate(float Amt) { return Amt > 0.f; }\n"
                "void ANetNoAuth::Server_Heal_Implementation(float Amt) { Health += Amt; }\n"
            ),
        },
        {
            "id": "cpp-bad-06",
            "language": "cpp",
            "expected_defect": True,
            "note": "Hot-path LoadSynchronous() stall",
            "code": (
                "void USlash::Play()\n{\n"
                "    UNiagaraSystem* Fx = SlashAsset.LoadSynchronous();\n}\n"
            ),
        },
        {
            "id": "cpp-bad-07",
            "language": "cpp",
            "expected_defect": True,
            "note": "Raw pointer via typedef alias / non-U prefix (subtle static-analysis limit)",
            "code": (
                "void UDynamic::Fetch()\n{\n"
                "    auto Loaded = Cast<UAnimMontage>(AssetPath.TryLoad());\n}\n"
            ),
        },
        # --- Clean Verse ---
        {
            "id": "vs-clean-01",
            "language": "verse",
            "expected_defect": False,
            "note": "Bounded loop: with Sleep inside race:",
            "code": (
                "RunTimer()<suspends> : void =\n"
                "    race:\n        Sleep(60.0)\n        loop:\n            Sleep(0.5)\n"
            ),
        },
        {
            "id": "vs-clean-02",
            "language": "verse",
            "expected_defect": False,
            "note": "Comment mentioning loop: and Gold -= must not trigger false positive",
            "code": (
                "# Previously used loop: without Sleep and set Gold -= Cost unchecked.\n"
                "SafeCheck(Gold : int, Cost : int) : logic =\n"
                "    if (Gold >= Cost) then true else false\n"
            ),
        },
        {
            "id": "vs-clean-03",
            "language": "verse",
            "expected_defect": False,
            "note": "Guarded option & map lookup inside if (...):",
            "code": (
                "GetScore(Scores : [string]int, Key : string) : int =\n"
                "    if (Val := Scores[Key]):\n        return Val\n    0\n"
            ),
        },
        {
            "id": "vs-clean-04",
            "language": "verse",
            "expected_defect": False,
            "note": "Atomic shop deduction after InFlight?, BagCount, and Gold >= Cost checks",
            "code": (
                "Buy(Cost : int, BagCount : int, BagCap : int, InFlight : logic) : void =\n"
                "    if (InFlight?): return\n"
                "    if (BagCount >= BagCap): return\n"
                "    if (Gold >= Cost):\n        set Gold -= Cost\n"
            ),
        },
        # --- Defective Verse ---
        {
            "id": "vs-bad-01",
            "language": "verse",
            "expected_defect": True,
            "note": "Unbounded loop: lacking Sleep/break",
            "code": (
                "SpinForever() : void =\n"
                "    loop:\n        set Counter += 1\n"
            ),
        },
        {
            "id": "vs-bad-02",
            "language": "verse",
            "expected_defect": True,
            "note": "Unchecked map index outside failure context",
            "code": (
                "ReadUnsafe(Scores : [string]int, Key : string) : int =\n"
                "    Val := Scores[Key]\n    Val\n"
            ),
        },
        {
            "id": "vs-bad-03",
            "language": "verse",
            "expected_defect": True,
            "note": "Non-atomic Gold deduction before balance check",
            "code": (
                "BuyUnsafe(Cost : int) : void =\n"
                "    set Gold -= Cost\n    GrantItem()\n"
            ),
        },
        {
            "id": "vs-bad-04",
            "language": "verse",
            "expected_defect": True,
            "note": "Unchecked map mutation outside if()",
            "code": (
                "StoreUnsafe(P : player, Val : int) : void =\n"
                "    set PlayerScores[P] = Val\n"
            ),
        },
    ]


def main() -> None:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    baseline = generate_frames(300, scenario="balanced", seed=101)
    candidate = generate_frames(300, scenario="regressed_candidate", seed=202)
    hitchy = generate_frames(240, scenario="hitchy_combat", seed=303)

    _write_csv(data_dir / "baseline_trace.csv", baseline)
    _write_csv(data_dir / "candidate_trace.csv", candidate)
    (data_dir / "hitchy_trace.json").write_text(
        json.dumps({"build_id": "combat-soak-hitchy", "frames": [f.model_dump() for f in hitchy]}, indent=2) + "\n",
        encoding="utf-8",
    )

    # Multi-scenario benchmark trace bundle keeping committed data/ strictly under 1 MB.
    scenarios = {
        "balanced": generate_frames(360, scenario="balanced", seed=11),
        "gamethread_bound": generate_frames(280, scenario="gamethread_bound", seed=12),
        "renderthread_bound": generate_frames(280, scenario="renderthread_bound", seed=13),
        "rhi_bound": generate_frames(280, scenario="rhi_bound", seed=14),
        "gpu_bound": generate_frames(280, scenario="gpu_bound", seed=15),
        "mixed_bound": generate_frames(280, scenario="mixed_bound", seed=16),
        "hitchy_combat": generate_frames(420, scenario="hitchy_combat", seed=17),
    }
    (data_dir / "benchmark_traces.json").write_text(
        json.dumps({name: [f.model_dump() for f in flist] for name, flist in scenarios.items()}) + "\n",
        encoding="utf-8",
    )

    (data_dir / "rubric_corpus.json").write_text(
        json.dumps(_build_rubric_corpus(), indent=2) + "\n", encoding="utf-8"
    )

    uefn_sample = {
        "island_id": "citadel-bastion-arena",
        "ceiling_units": 100000,
        "warning_ratio": 0.85,
        "tiers": {
            "meshes": 28400,
            "textures": 22100,
            "vfxNiagara": 14800,
            "devicesVerse": 9200,
            "audio": 6400,
            "landscapeCollision": 4100,
        },
        "network_kbps_per_client": 21.4,
        "network_budget_kbps": 28.0,
        "max_simultaneous_voices": 24,
        "audio_zones": [
            {"id": "forge", "label": "Foundry Forge", "x": 0.28, "y": 0.52, "inner": 60, "outer": 180, "reverb": "CavernStone", "priority": 3, "max_voices": 8},
            {"id": "rift", "label": "Glacier Rift Bridge", "x": 0.72, "y": 0.44, "inner": 50, "outer": 165, "reverb": "OpenSky", "priority": 2, "max_voices": 6},
            {"id": "sanctum", "label": "Boss Sanctum", "x": 0.50, "y": 0.24, "inner": 75, "outer": 220, "reverb": "CathedralHall", "priority": 4, "max_voices": 10},
        ],
    }
    (data_dir / "uefn_island_sample.json").write_text(
        json.dumps(uefn_sample, indent=2) + "\n", encoding="utf-8"
    )

    total_bytes = sum(p.stat().st_size for p in data_dir.iterdir() if p.is_file())
    print(f"Built data/ fixtures: {total_bytes / 1024:.1f} KiB ({total_bytes} bytes)")


if __name__ == "__main__":
    main()

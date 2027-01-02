# UE5 & UEFN Module Consolidation Map

All legacy standalone UE5 (`ue-01`..`ue-12`) and UEFN Verse (`vs-01`..`vs-12`) blueprints were consolidated into two cohesive, rubric-verified reference trees:

## `ue5_plugin/CombatArchitecturePlugin/`
| Legacy ID | Consolidated File(s) | Key Pattern |
|---|---|---|
| `ue-01` | `Public/GA_MeleeCombo.h`, `Private/GA_MeleeCombo.cpp` | `FScopedPredictionWindow`, `CommitAbility()`, cancel reset |
| `ue-02` | `Public/TickBudgetComponent.h`, `Private/TickBudgetComponent.cpp` | Distance-tiered `SetComponentTickInterval` |
| `ue-03` | `Public/TargetLockComponent.h`, `Private/TargetLockComponent.cpp` | `TObjectPtr<>` owned FX + `TWeakObjectPtr<AActor>` target |
| `ue-04` | `Public/StaminaRegenComponent.h`, `Private/StaminaRegenComponent.cpp` | `bCanEverTick = false`, `FTimerHandle` + delegates |
| `ue-05` | `Public/CombatInputBuffer.h`, `Private/CombatInputBuffer.cpp` | Priority input buffer queue + coyote-time window |
| `ue-06` | `Public/VfxOverdrawGuard.h`, `Private/VfxOverdrawGuard.cpp`, `Shaders/EmberCurlNoise.hlsl`, `Config/DefaultScalability.ini` | Niagara curl noise HLSL & overdraw budget tiers |
| `ue-07` | `Public/EnvQueryTest_CoverRubric.h`, `Private/EnvQueryTest_CoverRubric.cpp` | Normalized weighted EQS cover rubric |
| `ue-08` | `Public/CombatNetState.h`, `Private/CombatNetState.cpp` | `OnRep_` quantized snapshot + validated Server RPC |
| `ue-09` | `Public/AsyncFXLoader.h`, `Private/AsyncFXLoader.cpp` | `FStreamableManager::RequestAsyncLoad` weak lambda |
| `ue-10` | `Public/HeroAnimInstance.h`, `Private/HeroAnimInstance.cpp` | POD cache on GameThread, worker-safe evaluation |
| `ue-11` | `Public/TwilightRigController.h`, `Private/TwilightRigController.cpp`, `Config/LumenNanitePresets.ini` | Clamped directional twilight rig + Lumen/Nanite CVars |
| `ue-12` | `Evaluation/ue5_review_cases.json`, `Evaluation/eval_rubric.py` | Structured review cases synced with `ue5_qa.rubric_grader` |

## `uefn_verse/`
| Legacy ID | Consolidated File | Key Pattern |
|---|---|---|
| `vs-01` | `round_manager_device.verse` | `race:` coroutine lifecycle with clean cancellation |
| `vs-02` | `loadout_persistence.verse` | Versioned `<persistable>` `weak_map` schema migration |
| `vs-03` | `wave_director.verse` | Clamped guard count and HP escalation curve |
| `vs-04` | `elim_feed_hud.verse` | Bounded HUD queue preventing canvas growth |
| `vs-05` | `safe_option_audit.verse` | Guarded failable expressions & `option` helpers |
| `vs-06` | `config/memory_budget.json` | 100K island memory ceiling tier breakdown |
| `vs-07` | `capture_zone.verse` | Contested freeze territory state machine |
| `vs-08` | `boss_sequencer.verse` | Deterministic HP-ratio phase sequencer |
| `vs-09` | `combat_math.verse` | Clamped shield overflow damage solver |
| `vs-10` | `queue_guard.verse` | Duplicate-safe capacity-limited matchmaking queue |
| `vs-11` | `config/audio_zones.json` | Spatial audio radii, reverb presets, and voice caps |
| `vs-12` | `shop_transaction.verse` | Atomic pre-validated purchase preventing double-spend |

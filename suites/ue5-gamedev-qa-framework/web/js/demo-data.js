/* Deterministic offline presets for the UE5 & UEFN GameDev QA Workbench. */
window.UE5_QA_DATA = (() => {
  function seededRandom(seed) {
    let s = seed >>> 0;
    return () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  function makeFrames(count, scenario, seed) {
    const rng = seededRandom(seed);
    const out = [];
    for (let i = 0; i < count; i++) {
      let gt = 5.3 + (rng() - 0.5) * 1.4;
      let rt = 4.6 + (rng() - 0.5) * 1.0;
      let rhi = 2.4 + (rng() - 0.5) * 0.7;
      let gpu = 7.1 + (rng() - 0.5) * 1.6;
      let drawCalls = Math.round(1420 + (rng() - 0.5) * 320);
      let overdraw = 1.6 + rng() * 0.45;
      let gc = 0;
      let pso = 0;
      let mem = 3420 + rng() * 55 + i * 0.08;
      let net = 16.5 + (rng() - 0.5) * 4;

      if (scenario === "gamethread_bound") {
        gt = 15.6 + rng() * 3.1;
        gpu = 8.4 + rng() * 1.2;
      } else if (scenario === "gpu_bound") {
        gpu = 18.2 + rng() * 3.6;
        drawCalls = Math.round(2200 + rng() * 380);
      } else if (scenario === "hitchy_combat") {
        if (i % 48 === 12) {
          gc = 15.5 + rng() * 6.5;
          gt += gc;
        } else if (i % 61 === 29) {
          pso = 3;
          rt += 18.5 + rng() * 5.0;
          gpu += 7.0;
        } else if (i % 43 === 37) {
          overdraw = 4.4 + rng() * 1.2;
          drawCalls = 2980 + Math.round(rng() * 420);
          gpu += 15.5 + rng() * 4.0;
        }
      } else if (scenario === "regressed_candidate") {
        gt += 2.8 + rng() * 1.1;
        rt += 2.0 + rng() * 0.9;
        gpu += 4.2 + rng() * 1.8;
        mem += 760;
        overdraw += 1.35;
        if (i % 40 === 10) {
          gc = 16.0;
          gt += gc;
        }
        if (i % 52 === 25) {
          pso = 3;
          rt += 14.0;
        }
      }

      const ft = Math.max(gt, rt, rhi, gpu) + 0.45 + rng() * 0.65;
      out.push({
        frame_index: i,
        frame_time_ms: Number(ft.toFixed(3)),
        game_thread_ms: Number(gt.toFixed(3)),
        render_thread_ms: Number(rt.toFixed(3)),
        rhi_thread_ms: Number(rhi.toFixed(3)),
        gpu_time_ms: Number(gpu.toFixed(3)),
        draw_calls: drawCalls,
        niagara_particles: overdraw > 3.5 ? 28500 : 4200,
        overdraw_ratio: Number(overdraw.toFixed(3)),
        memory_mb: Number(mem.toFixed(2)),
        gc_pause_ms: Number(gc.toFixed(2)),
        pso_compiles: pso,
        net_kbps: Number(net.toFixed(2)),
      });
    }
    return out;
  }

  const RUBRIC_PRESETS = {
    cpp_bad_multi: {
      lang: "cpp",
      code: `UCLASS()
class UCombatActorComp : public UActorComponent
{
    GENERATED_BODY()
public:
    AActor* RawTarget = nullptr;

    UFUNCTION(Server, Reliable)
    void Server_ApplyDamage(float Amount);

    void PlaySlash()
    {
        UNiagaraSystem* Fx = SlashAsset.LoadSynchronous();
    }
};`,
    },
    cpp_clean_ref: {
      lang: "cpp",
      code: `UCLASS()
class UTargetLockComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UPROPERTY(EditDefaultsOnly)
    TObjectPtr<UNiagaraSystem> LockReticleFX = nullptr;

    TWeakObjectPtr<AActor> CurrentTarget;

    UFUNCTION(Server, Reliable, WithValidation)
    void Server_RequestComboStep(uint8 Stage);
};

bool UTargetLockComponent::Server_RequestComboStep_Validate(uint8 Stage)
{
    return Stage <= 4;
}

void UTargetLockComponent::Server_RequestComboStep_Implementation(uint8 Stage)
{
    if (!HasAuthority()) return;
}`,
    },
    cpp_anim_race: {
      lang: "cpp",
      code: `void UHeroAnimInstance::NativeThreadSafeUpdateAnimation(float DeltaSeconds)
{
    Super::NativeThreadSafeUpdateAnimation(DeltaSeconds);
    if (const APawn* Pawn = TryGetPawnOwner())
    {
        GroundSpeed = Pawn->GetVelocity().Size2D();
    }
}`,
    },
    vs_bad_shop: {
      lang: "verse",
      code: `BuyItem(Cost : int) : void =
    set Gold -= Cost
    loop:
        set Retries += 1`,
    },
    vs_clean_ref: {
      lang: "verse",
      code: `TryPurchase(Gold : int, Cost : int, BagCount : int, BagCap : int, InFlight : logic) : void =
    if (InFlight?): return
    if (BagCount >= BagCap): return
    if (Gold >= Cost):
        set Gold -= Cost

RunRound()<suspends> : void =
    race:
        Sleep(60.0)
        loop:
            Sleep(0.5)`,
    },
    vs_comment_trap: {
      lang: "verse",
      code: `# Legacy review note: old loop: lacked Sleep and ran set Gold -= Cost unchecked.
GetScore(Scores : [string]int, Key : string) : int =
    if (Val := Scores[Key]):
        return Val
    0`,
    },
  };

  const UEFN_DEFAULT = {
    island_id: "citadel-bastion-arena",
    ceiling_units: 100000,
    warning_ratio: 0.85,
    tiers: {
      meshes: 28400,
      textures: 22100,
      vfxNiagara: 14800,
      devicesVerse: 9200,
      audio: 6400,
      landscapeCollision: 4100,
    },
    network_kbps_per_client: 21.4,
    network_budget_kbps: 28.0,
    max_simultaneous_voices: 24,
    audio_zones: [
      { id: "forge", label: "Foundry Forge", x: 0.28, y: 0.52, inner: 60, outer: 180, reverb: "CavernStone", priority: 3, max_voices: 8 },
      { id: "rift", label: "Glacier Rift Bridge", x: 0.72, y: 0.44, inner: 50, outer: 165, reverb: "OpenSky", priority: 2, max_voices: 6 },
      { id: "sanctum", label: "Boss Sanctum", x: 0.50, y: 0.24, inner: 75, outer: 220, reverb: "CathedralHall", priority: 4, max_voices: 10 },
    ],
  };

  return { makeFrames, RUBRIC_PRESETS, UEFN_DEFAULT };
})();

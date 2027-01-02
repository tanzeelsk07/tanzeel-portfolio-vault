using { /Verse.org/Simulation }

# Explicit boss arena phase sequencer with deterministic health-ratio thresholds.
boss_phase := enum{Dormant, Cleave, EmberStorm, Enrage}

ComputePhaseFromHp(HpRatio : float) : boss_phase =
    Clamped := Clamp(HpRatio, 0.0, 1.0)
    if (Clamped <= 0.25) then boss_phase.Enrage
    else if (Clamped <= 0.55) then boss_phase.EmberStorm
    else if (Clamped < 0.99) then boss_phase.Cleave
    else boss_phase.Dormant

RunPhaseTransitionDelay(TargetPhase : boss_phase)<suspends> : void =
    case (TargetPhase):
        boss_phase.EmberStorm => Sleep(1.2)
        boss_phase.Enrage => Sleep(0.8)
        _ => Sleep(0.25)

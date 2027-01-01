using { /Verse.org/Simulation }

# EXAMPLE boss state machine with explicit phase transitions
boss_phase := enum{Dormant, Cleave, EmberStorm, Enrage}

ComputePhaseFromHp(HpRatio : float) : boss_phase =
    if (HpRatio <= 0.25) then boss_phase.Enrage
    else if (HpRatio <= 0.55) then boss_phase.EmberStorm
    else if (HpRatio < 0.99) then boss_phase.Cleave
    else boss_phase.Dormant

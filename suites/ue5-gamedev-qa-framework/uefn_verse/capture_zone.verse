# Deterministic territory capture state machine with contested freeze and clamped progress.
zone_owner := enum{Neutral, Vanguard, Obsidian}

capture_zone_logic := class:
    CaptureRatePerSecond : float = 18.0
    var Progress : float = 0.0
    var Owner : zone_owner = zone_owner.Neutral

    StepCapture(Attackers : int, Defenders : int, Dt : float) : void =
        if (Dt <= 0.0):
            return
        if (Attackers > 0 and Defenders > 0):
            return
        Delta := ((Attackers - Defenders) * CaptureRatePerSecond) * Dt
        set Progress = Clamp(Progress + Delta, 0.0, 100.0)
        if (Progress >= 100.0):
            set Owner = zone_owner.Vanguard
        else if (Progress <= 0.0):
            set Owner = zone_owner.Neutral

# EXAMPLE territory capture state logic
zone_owner := enum{Neutral, Vanguard, Obsidian}

capture_zone_logic := class:
    var Progress : float = 0.0
    var Owner : zone_owner = zone_owner.Neutral

    StepCapture(Attackers : int, Defenders : int, Dt : float) : void =
        if (Attackers > 0 and Defenders > 0):
            return # Contested freeze — do not drift progress
        Delta := ((Attackers - Defenders) * 18.0) * Dt
        set Progress = Clamp(Progress + Delta, 0.0, 100.0)

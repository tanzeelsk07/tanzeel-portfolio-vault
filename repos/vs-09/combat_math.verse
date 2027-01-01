# EXAMPLE clamped damage and shield overflow solver
damage_result := struct:
    RemainingShield : float
    RemainingHealth : float

ApplyHit(Shield : float, Health : float, RawDmg : float, Mult : float) : damage_result =
    SafeDmg := if (RawDmg > 0.0 and Mult > 0.0) then RawDmg * Mult else 0.0
    ShieldAbsorb := if (SafeDmg <= Shield) then SafeDmg else Shield
    Overflow := SafeDmg - ShieldAbsorb
    NextHp := if (Health - Overflow > 0.0) then Health - Overflow else 0.0
    damage_result{RemainingShield := Shield - ShieldAbsorb, RemainingHealth := NextHp}

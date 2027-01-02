# Clamped damage mitigation and shield overflow solver preventing negative HP or NaN multipliers.
damage_result := struct:
    RemainingShield : float
    RemainingHealth : float
    AbsorbedDamage : float

ApplyHit(Shield : float, Health : float, RawDmg : float, Mult : float) : damage_result =
    SafeShield := if (Shield > 0.0) then Shield else 0.0
    SafeHealth := if (Health > 0.0) then Health else 0.0
    SafeDmg := if (RawDmg > 0.0 and Mult > 0.0) then RawDmg * Mult else 0.0
    ShieldAbsorb := if (SafeDmg <= SafeShield) then SafeDmg else SafeShield
    Overflow := SafeDmg - ShieldAbsorb
    NextHp := if (SafeHealth - Overflow > 0.0) then SafeHealth - Overflow else 0.0
    damage_result{
        RemainingShield := SafeShield - ShieldAbsorb,
        RemainingHealth := NextHp,
        AbsorbedDamage := ShieldAbsorb
    }

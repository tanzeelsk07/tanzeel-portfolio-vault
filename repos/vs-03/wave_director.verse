using { /Verse.org/Simulation }

# EXAMPLE bounded escalation wave formula
wave_director := class:
    MaxConcurrentGuards : int = 24

    ComputeWaveSize(WaveIndex : int) : int =
        Raw := 4 + (WaveIndex * 2)
        if (Raw > MaxConcurrentGuards) then MaxConcurrentGuards else Raw

    ComputeHpMultiplier(WaveIndex : int) : float =
        1.0 + (0.14 * (WaveIndex * 1.0))

using { /Verse.org/Simulation }

# Bounded escalation director keeping concurrent AI actors strictly inside island perf limits.
wave_director := class:
    MaxConcurrentGuards : int = 24
    BaseWaveCount : int = 4
    GuardsPerWaveStep : int = 2

    ComputeWaveSize(WaveIndex : int) : int =
        SafeWave := if (WaveIndex > 0) then WaveIndex else 0
        Raw := BaseWaveCount + (SafeWave * GuardsPerWaveStep)
        if (Raw > MaxConcurrentGuards) then MaxConcurrentGuards else Raw

    ComputeHpMultiplier(WaveIndex : int) : float =
        SafeWave := if (WaveIndex > 0) then WaveIndex else 0
        RawMult := 1.0 + (0.14 * (SafeWave * 1.0))
        if (RawMult > 4.5) then 4.5 else RawMult

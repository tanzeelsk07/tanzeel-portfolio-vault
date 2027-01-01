using { /Fortnite.com/Devices }
using { /Verse.org/Simulation }

# EXAMPLE Verse device: structured race: eliminates leaked timers
round_manager_device := class(creative_device):
    @editable RoundDurationSeconds : float = 60.0
    var CurrentRound : int = 0

    RunRound()<suspends> : void =
        set CurrentRound += 1
        race:
            Sleep(RoundDurationSeconds)
            WaitForTeamElimination()
        EndCurrentRound()

    WaitForTeamElimination()<suspends> : void =
        Sleep(18.0) # Placeholder signal for elimination event

    EndCurrentRound() : void =
        Print("Example Round {CurrentRound} ended cleanly — zero orphaned tasks.")

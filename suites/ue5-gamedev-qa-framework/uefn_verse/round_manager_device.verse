using { /Fortnite.com/Devices }
using { /Verse.org/Simulation }

# Structured round lifecycle using race: to prevent orphaned timers or dangling coroutines.
round_manager_device := class(creative_device):
    @editable RoundDurationSeconds : float = 60.0
    @editable IntermissionSeconds : float = 8.0
    var CurrentRound : int = 0
    var RoundActive : logic = false

    RunRound()<suspends> : void =
        set CurrentRound += 1
        set RoundActive = true
        race:
            Sleep(RoundDurationSeconds)
            WaitForTeamElimination()
        EndCurrentRound()

    WaitForTeamElimination()<suspends> : void =
        loop:
            if (not RoundActive?):
                break
            Sleep(0.5)

    EndCurrentRound() : void =
        set RoundActive = false
        Print("Round {CurrentRound} ended cleanly with structured cancellation.")

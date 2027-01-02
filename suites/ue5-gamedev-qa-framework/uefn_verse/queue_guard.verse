# Duplicate-safe party matchmaking queue guard with explicit capacity ceiling.
queue_manager := class:
    MaxSlots : int = 16
    var Members : []int = array{}

    TryEnqueue(PlayerHash : int) : logic =
        if (Members.Length >= MaxSlots):
            return false
        for (Existing : Members):
            if (Existing = PlayerHash):
                return false
        set Members += array{PlayerHash}
        true

    ClearQueue() : void =
        set Members = array{}

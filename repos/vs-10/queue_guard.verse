# EXAMPLE duplicate-safe party queue guard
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

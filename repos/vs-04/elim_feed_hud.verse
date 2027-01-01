using { /UnrealEngine.com/Temporary/UI }
using { /Verse.org/Colors }

# EXAMPLE safe-zone anchored HUD feed queue
elim_feed_controller := class:
    MaxVisibleRows : int = 5
    var Rows : []string = array{}

    PushEntry(Message : string) : void =
        Next := array{Message} + Rows
        if (Next.Length > MaxVisibleRows, Trimmed := Next.Slice[0, MaxVisibleRows]):
            set Rows = Trimmed
        else:
            set Rows = Next

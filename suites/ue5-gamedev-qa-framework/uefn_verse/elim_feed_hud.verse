using { /UnrealEngine.com/Temporary/UI }
using { /Verse.org/Colors }

# Bounded elimination feed queue preventing unbounded widget tree growth on HUD canvas.
elim_feed_controller := class:
    MaxVisibleRows : int = 5
    var Rows : []string = array{}

    PushEntry(Message : string) : void =
        Next := array{Message} + Rows
        if (Next.Length > MaxVisibleRows, Trimmed := Next.Slice[0, MaxVisibleRows]):
            set Rows = Trimmed
        else:
            set Rows = Next

    ClearFeed() : void =
        set Rows = array{}

# EXAMPLE compile-safe decides / option patterns
GetElementSafe(Items : []int, Index : int) : option(int) =
    if (Index >= 0, Val := Items[Index]):
        return option{Val}
    false

LookupScoreOrZero(Scores : [string]int, Key : string) : int =
    if (Val := Scores[Key]):
        return Val
    0

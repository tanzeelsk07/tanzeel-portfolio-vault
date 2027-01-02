# Compile-safe failable expression and option helpers enforcing explicit fallback paths.
GetElementSafe(Items : []int, Index : int) : option(int) =
    if (Index >= 0, Index < Items.Length, Val := Items[Index]):
        return option{Val}
    false

LookupScoreOrZero(Scores : [string]int, Key : string) : int =
    if (Val := Scores[Key]):
        return Val
    0

UnwrapOrDefault(MaybeValue : option(int), Fallback : int) : int =
    if (Value := MaybeValue?):
        return Value
    Fallback

using { /Verse.org/Simulation }

# Versioned persistable player loadout schema backed by weak_map with safe fallback initialization.
player_loadout_data := class<final><persistable>:
    SchemaVersion : int = 2
    PrimarySlot : int = 101
    SecondarySlot : int = 204
    RelicCharges : int = 3

var PlayerLoadouts : weak_map(player, player_loadout_data) = map{}

GetSafeLoadout(P : player)<transacts> : player_loadout_data =
    if (Existing := PlayerLoadouts[P]):
        if (Existing.SchemaVersion = 2):
            return Existing
        return player_loadout_data{
            SchemaVersion := 2,
            PrimarySlot := Existing.PrimarySlot,
            SecondarySlot := 204,
            RelicCharges := Existing.RelicCharges
        }
    player_loadout_data{}

SaveLoadout(P : player, Data : player_loadout_data)<transacts> : void =
    if (set PlayerLoadouts[P] = Data) {}

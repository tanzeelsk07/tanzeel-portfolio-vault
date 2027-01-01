using { /Verse.org/Simulation }

# EXAMPLE versioned persistable data schema
player_loadout_data := class<final><persistable>:
    SchemaVersion : int = 2
    PrimarySlot : int = 101
    RelicCharges : int = 3

var PlayerLoadouts : weak_map(player, player_loadout_data) = map{}

GetSafeLoadout(P : player)<transacts> : player_loadout_data =
    if (Existing := PlayerLoadouts[P]):
        return Existing
    player_loadout_data{}

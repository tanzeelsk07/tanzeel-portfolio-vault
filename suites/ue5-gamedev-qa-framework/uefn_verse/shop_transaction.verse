# Atomic purchase validator preventing double-spend, negative balance, or inventory overflow.
shop_result := enum{Purchased, InsufficientGold, InventoryFull, DuplicateClick, InvalidPrice}

TryPurchase(Gold : int, Cost : int, BagCount : int, BagCap : int, InFlight : logic) : shop_result =
    if (InFlight?):
        return shop_result.DuplicateClick
    if (Cost <= 0):
        return shop_result.InvalidPrice
    if (BagCount >= BagCap):
        return shop_result.InventoryFull
    if (Gold < Cost):
        return shop_result.InsufficientGold
    shop_result.Purchased

CommitPurchase(Gold : int, Cost : int, BagCount : int, BagCap : int, InFlight : logic) : int =
    Outcome := TryPurchase(Gold, Cost, BagCount, BagCap, InFlight)
    if (Outcome = shop_result.Purchased):
        return Gold - Cost
    Gold

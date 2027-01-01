# EXAMPLE idempotent purchase check preventing double-spend
shop_result := enum{Purchased, InsufficientGold, InventoryFull, DuplicateClick}

TryPurchase(Gold : int, Cost : int, BagCount : int, BagCap : int, InFlight : logic) : shop_result =
    if (InFlight?):
        return shop_result.DuplicateClick
    if (BagCount >= BagCap):
        return shop_result.InventoryFull
    if (Gold < Cost):
        return shop_result.InsufficientGold
    shop_result.Purchased

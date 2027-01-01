def estimate_batch(cases: int, in_tok: int, out_tok: int, price_in_per_m: float, price_out_per_m: float, cache_hit: float = 0.0) -> float:
    billable_in = cases * in_tok * (1.0 - cache_hit * 0.75)
    billable_out = cases * out_tok
    return round((billable_in / 1e6) * price_in_per_m + (billable_out / 1e6) * price_out_per_m, 4)

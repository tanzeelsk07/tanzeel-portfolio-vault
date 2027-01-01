# Marketing Attribution, A/B Testing & Unit Economics

- **Attribution Conservation:** All 5 models (`first_touch`, `last_touch`, `linear`, `time_decay`, `position_based`) normalize per-journey weights to sum to `1.0`, guaranteeing channel sums match total conversion revenue within floating-point precision (`< 1e-9`).
- **A/B Testing & SRM:** Combines two-proportion z-test, 95% unpooled CI, optional Welch's t-test for continuous metrics, MDE sample-size calculator, chi-square Sample Ratio Mismatch (`df=1`, alert `p < 0.01`), and deterministic Beta-Binomial posterior simulation (`2,000` draws).
- **Unit Economics:** `Net Revenue = Gross - Refunds`, `CM1 = Net - COGS`, `CM2 = CM1 - Shipping - Payment Fee`, `CM3 = CM2 - Marketing Spend`.

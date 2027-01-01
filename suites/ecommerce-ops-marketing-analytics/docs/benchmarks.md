# Benchmarks & Calibration Analysis

- Initial SLA logistic parameters (`intercept=-2.2`, `threshold=0.55`) produced `FPR=0.8333` on healthy tickets. Recalibrating to `intercept=-3.9`, `threshold=0.65` raised SLA F1 from `0.7633` to **`0.8693`** while cutting FPR to **`0.3229`** at **`0.9535`** recall.
- Adding realistic multi-intent customer tickets dropped intent macro-F1 from artificial `1.0` to an honest **`0.9002`**, reflecting genuine overlap between late deliveries, wrong items, and refund status inquiries.
- Attribution revenue conservation max error across `750` journeys × `5` models: **`1.3970e-09`**.
- DuckDB analytical queries average `56–68 ms` p50 end-to-end including Arrow transfer from SQLite WAL.

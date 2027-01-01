# Reproducible Benchmarks & Scale Profiles

## 1. Matching Throughput & Accuracy (`scripts/run_benchmark.py`)

Measured directly on this host (Python `3.12.16`, seed `42`, anomaly rate `5%`, `25,200` UPI rows + `25,193` bank settlement rows = **`50,393` total ledger rows**):

| Metric | Value |
| :--- | ---: |
| **Total Ledger Rows** | `50,393` |
| **Processing Time** | `6,617.78 ms` |
| **Throughput** | **`7,614.8 rows/sec`** |
| **Peak Traced Memory** | `24.12 MB` |
| **Match Rate** | `96.73%` |
| **True Positives (TP)** | `1,416` |
| **False Positives (FP)** | `0` |
| **False Negatives (FN)** | `0` |
| **True Negatives (TN)** | `48,977` |
| **Precision** | **`1.0000`** |
| **Recall** | **`1.0000`** |
| **F1 Score** | **`1.0000`** |
| **Matthews Corr. Coef. (MCC)** | **`1.0000`** |

Reproduce:
```bash
PYTHONPATH=src python3 scripts/run_benchmark.py --rows 25000 --seed 42 --anomaly-rate 0.05
```

## 2. Scale Artifact Profiles (`scripts/build_scale_artifacts.py`)

All generated datasets live strictly under gitignored `artifacts/` (`SQLite WAL` + `DuckDB` + `ZSTD Parquet` + `JSONL` + `manifest.json`).

| Profile | Paired Rows | Total Ledger Rows | Target Artifact Size | Command |
| :--- | ---: | ---: | :--- | :--- |
| `smoke` | `110,000` | `220,000` | `50 – 100 MB` | `python3 scripts/build_scale_artifacts.py --profile smoke` |
| `standard` | `900,000` | `1,800,000` | `500 MB – 1.0 GB` | `python3 scripts/build_scale_artifacts.py --profile standard` |
| `enterprise` | `3,050,000` | `6,100,000` | `1.0 – 2.5 GB` | `python3 scripts/build_scale_artifacts.py --profile enterprise` |

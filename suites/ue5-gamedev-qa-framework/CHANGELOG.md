# Changelog

## 3.0.0 (2027-01-01)
- Consolidated 12 Unreal Engine 5 C++/HLSL/INI modules into `ue5_plugin/CombatArchitecturePlugin/`.
- Consolidated 10 UEFN Verse gameplay modules and island/memory/audio manifests into `uefn_verse/`.
- Added Python Unreal Insights telemetry analyzer (`avg`, `1% low`, `0.1% low` FPS, `p50`/`p95`/`p99`, bottleneck classification, GC/PSO/overdraw hitch tagging).
- Added build-over-build regression CI gate comparator (`PASS` / `WARN` / `FAIL`).
- Added comment-aware static rubric grader for UE5 C++ (5 rules) and UEFN Verse (3 rules) verified directly against the consolidated reference codebase.
- Added FastAPI service (`:8007`), typed sync/async `httpx` SDK, CLI (`ue5-qa`), 4-tab Precision Editorial Workbench UI, OpenAPI 3.1 + JSON schemas, Hypothesis property tests, Locust load script, Dockerfile, K8s/Helm/Prometheus/Grafana manifests, and DuckDB/Parquet/JSONL scale artifact builder.

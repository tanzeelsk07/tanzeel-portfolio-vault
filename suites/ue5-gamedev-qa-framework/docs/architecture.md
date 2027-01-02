# Architecture

The **UE5 & UEFN GameDev QA Framework** unifies runtime telemetry QA, build-over-build regression CI gating, UEFN 100K island auditing, and comment-aware C++/Verse static rubric grading around one Python 3.11+ package (`ue5_qa`).

## System Data Flow

```mermaid
flowchart LR
  Trace[Unreal Insights CSV / JSON] --> Analyzer[telemetry.analyzer]
  Manifest[UEFN Memory & Audio Manifest] --> Uefn[telemetry.uefn_audit]
  Code[UE5 C++ / UEFN Verse Source] --> Grader[rubric_grader.grader]
  Analyzer --> Comp[regression.comparator]
  Analyzer --> API[FastAPI :8007]
  Comp --> API
  Uefn --> API
  Grader --> API
  API --> SDK[Ue5QaClient / AsyncUe5QaClient]
  API --> UI[4-Tab Workbench UI]
  Scale[build_scale_artifacts.py] --> Lake[Parquet + JSONL + DuckDB]
```

## UE5 GAS Melee Combo State Machine

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Validating: ActivateAbility()
  Validating --> Idle: Missing ASC / CommitAbility() false
  Validating --> Predicting: FScopedPredictionWindow
  Predicting --> PlayingMontage: ReadyForActivation()
  PlayingMontage --> Idle: OnMontageCompleted()
  PlayingMontage --> ResetCombo: OnMontageCancelled / Interrupted
  ResetCombo --> Idle: ComboIndex = 0
```

## UEFN Verse Round, Wave & Shop Flow

```mermaid
stateDiagram-v2
  [*] --> RoundStart
  RoundStart --> ActiveCombat: race { Sleep(RoundDuration), WaitForTeamElimination }
  ActiveCombat --> ShopCheck: PlayerPurchaseRequest
  ShopCheck --> Deducted: !InFlight && Bag<Cap && Gold>=Cost
  ShopCheck --> Rejected: GuardFailed (atomic rollback)
  ActiveCombat --> RoundEnd: Timer or Elimination wins race
  RoundEnd --> [*]
```

## Module Boundaries
- `src/ue5_qa/telemetry/`: Stateless CSV/JSON parsers, percentile & tail-FPS engine, bottleneck classifier, UEFN 100K budget & audio overlap auditor.
- `src/ue5_qa/rubric_grader/`: Lexer-based comment/string strippers for C++ and Verse paired with 8 explainable rules.
- `src/ue5_qa/regression/`: Threshold-driven CI gate evaluator guaranteeing `compare(A, A) == PASS`.
- `src/ue5_qa/api/`: FastAPI app factory, Prometheus `/metrics`, request-ID middleware, and static workbench hosting.
- `ue5_plugin/CombatArchitecturePlugin/` & `uefn_verse/`: Reference game-code modules scanned directly during CI tests.

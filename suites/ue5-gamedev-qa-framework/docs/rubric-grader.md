# UE5 C++ & UEFN Verse Static Rubric Grader

## Comment-Aware Preprocessing
Before rule evaluation, the grader replaces C++ (`//`, `/* */`), Verse (`#`, nested `<# #>`), and string literal contents with spaces while preserving line breaks. Line numbers reported in findings remain 1:1 with the submitted source file, and documentation comments referencing legacy antipatterns do not trigger false positives.

## Rule Catalog

| Rule ID | Language | Severity | Penalty | Summary |
|---|---|---|---|---|
| `UE_GC_RAW_PTR` | `cpp` | CRITICAL | 30 | Raw `U*`/`A*` class field lacking `UPROPERTY()`, `TObjectPtr<>`, or `TWeakObjectPtr<>` |
| `UE_TICK_UNTHROTTLED` | `cpp` | MEDIUM | 16 | `bCanEverTick = true` without explicit non-zero `TickInterval` |
| `UE_ANIM_THREAD_UNSAFE` | `cpp` | HIGH | 28 | Unsafe `UObject`/World calls inside `NativeThreadSafeUpdateAnimation` |
| `UE_SERVER_RPC_UNVALIDATED` | `cpp` | CRITICAL | 32 | Server RPC missing `WithValidation`, `_Validate`, or `HasAuthority()` |
| `UE_SYNC_LOAD_STALL` | `cpp` | MEDIUM | 18 | `LoadSynchronous()` / `StaticLoadObject()` outside `#if WITH_EDITOR` |
| `VERSE_UNBOUNDED_LOOP` | `verse` | HIGH | 28 | `loop:` block lacking `Sleep(...)`, `break`, `return`, or `race:` |
| `VERSE_OPTION_UNSAFE_UNWRAP` | `verse` | HIGH | 24 | Fallible map/array indexing or `?` unwrap outside failure context |
| `VERSE_SHOP_NONATOMIC` | `verse` | CRITICAL | 32 | Currency deduction before `InFlight?`, `BagCount < BagCap`, or `Gold >= Cost` |

## Scoring & Verdict Thresholds
- Starts at `100.0`, subtracts rule penalties, clamps at `0.0`.
- `REJECT`: any `CRITICAL` or `HIGH` finding, OR score `< 70.0`.
- `NEEDS_REVISION`: only `MEDIUM`/`LOW` findings and score `>= 70.0`.
- `PASS`: zero findings (`100.0`).

## Known Static-Analysis Trade-Offs
- A multi-line `UPROPERTY(...)` macro spanning more than 3 lines above a raw member pointer can yield a false positive (`cpp-edge-01`).
- Type-aliased raw pointers (`auto` locals from `TryLoad()`) outside class member fields fall outside single-file regex scope (`cpp-bad-07`).

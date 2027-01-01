# Audit Diff Notes (Example)
- **Bug Caught:** Unscoped prediction activation caused montage state drift when RTT exceeded 220ms.
- **Root Cause:** Client incremented `ComboIndex` before verifying `CommitAbility()` and lacked `FScopedPredictionWindow`.
- **Fix:** Guard `CommitAbility`, bind `OnInterrupted`/`OnCancelled` to reset index, and scope prediction explicitly.

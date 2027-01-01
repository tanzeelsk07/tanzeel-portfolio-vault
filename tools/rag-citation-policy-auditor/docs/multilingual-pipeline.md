# Multilingual Pipeline (EN, HI, MR, Hinglish)

## Normalization
- **Unicode NFC** merges decomposed combining sequences so Devanagari token hashes remain canonical.
- **Zero-width noise** (`\u200b`, `\u200e`, `\u200f`, `\ufeff`) is removed while preserving ZWJ/ZWNJ inside valid conjuncts.
- **Devanagari digit folding** maps `०-९` to `0-9` before numeric, currency, citation, and date checks.

## Script & Lexical Detection
- Distinguishes Marathi (`mr`) from Hindi (`hi`) via retroflex markers (`ळ`, `ऱ`) and lexical vocab (`आहे`, `नाही`, `परतावा`, `हमीपत्र`, `तपासणी`).
- Detects code-mixed `hinglish` when Latin tokens carry `>= 2` Hindi markers (`hai`, `nahi`, `wapas`, `aapka`, `turant`) or mixed Devanagari/Latin text.

## Known Morphological Edge Case Fixed
In Marathi, `"हमी"` (guarantee) is a substring prefix of `"हमीपत्र"` (warranty). The verifier skips `"हमी"` whenever it occurs strictly as part of `"हमीपत्र"`, eliminating false `EXCEPTION_MISSING` triggers on valid warranty clauses.

## Cross-Script Concepts & Hybrid Scoring
`tokenize_multilingual()` folds core legal/consumer terms across scripts (e.g., `refund`/`वापसी`/`परतावा`/`wapas` → `refund`). Ranking blends lexical overlap (`0.35`), cosine similarity (`0.25`), character 4-gram Jaccard (`0.20`), hashing-embedder cosine (`0.10`), and normalized BM25 (`0.10`).

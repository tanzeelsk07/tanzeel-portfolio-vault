# Multilingual NLP Toolkit (EN / HI / MR)

- **Normalization (`normalize.py`):** Unicode NFC canonicalization, zero-width stripping (`\u200b`–`\u200f`, `\ufeff`, `\u2060`), Devanagari digit folding (`०–९ → 0–9`), and whitespace collapsing. Guaranteed idempotent by Hypothesis property tests.
- **Script & CMI (`scripts.py`):** Measures Latin vs Devanagari character ratios, computes word-level Gambäck–Das **Code-Mixing Index** `100 * (1 - max(w_lang)/w_total)`, estimates BPE token density (`~45 tok/100 chars` Devanagari vs `~25` Latin), and classifies `en`, `hi`, `mr`, `hinglish`, `mr_en`, or `mixed`.
- **Parity Audits (`parity.py`):** Compares normalized numeric sets, negation polarity across English/Hindi/Marathi/Romanized cues, core intent keywords, length expansion ratio (`0.35–2.6×`), and transliteration spelling consistency.

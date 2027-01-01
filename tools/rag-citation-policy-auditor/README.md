# RAG Citation & Policy Auditor (Python CLI + Browser App)

[![Live App](https://img.shields.io/badge/Live_App-GitHub_Pages-e8b86d?style=flat-square)](https://tanzeelsk07.github.io/rag-citation-policy-auditor/)

Sentence-level claim verifier checking AI answers against source policies, contracts, or UE5 docs. Flags `NUMERIC_MISMATCH`, `EXCEPTION_MISSING`, and `UNSUPPORTED` claims with groundedness % scoring.

## Usage (Python CLI)
```bash
python3 -m unittest discover -s tests -v
python3 auditor.py --source source.txt --answer answer.txt --format md
```

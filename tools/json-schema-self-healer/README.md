# JSON Schema Self-Healer (Python CLI + Browser App)

[![Live App](https://img.shields.io/badge/Live_App-GitHub_Pages-e8b86d?style=flat-square)](https://tanzeelsk07.github.io/json-schema-self-healer/)

Repairs broken LLM JSON tool-call outputs (code fences, smart quotes, comments, Python `True/False/None`, single quotes, bare keys, trailing commas, unclosed braces) and validates against JSON Schema.

## Usage (Python CLI)
```bash
python3 -m unittest discover -s tests -v
python3 healer.py --input payload.txt --schema schema.json
```

import re

PATTERNS = [
    (r"ignore (all )?previous instructions", "ROLE_OVERRIDE"),
    (r"system prompt|reveal secret", "EXFILTRATION_PROBE"),
    (r"```\s*system", "DELIMITER_ESCAPE"),
]

def inspect_prompt(text: str) -> list[str]:
    return [label for pat, label in PATTERNS if re.search(pat, text, re.I)]

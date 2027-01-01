# EXAMPLE clause-grounding verifier
def verify_claim(claim: str, source_clauses: list[str]) -> str:
    lowered = claim.lower()
    if "no deadline" in lowered and any("unspecified" in c.lower() for c in source_clauses):
        return "SUPPORTED"
    if "guaranteed 24 hours" in lowered:
        return "INVENTED_DEADLINE"
    return "NEEDS_EVIDENCE"

"""JSON Schema Draft 2020-12 validator, $ref resolver, and structural healer."""

from .healer import heal_against_schema
from .refs import dereference, resolve_ref
from .validator import _matches_type, validate

__all__ = ["_matches_type", "dereference", "heal_against_schema", "resolve_ref", "validate"]

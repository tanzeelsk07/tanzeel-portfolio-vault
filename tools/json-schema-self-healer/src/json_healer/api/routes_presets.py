"""Built-in coding-AI schema presets and failure taxonomy discovery endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ..coding_eval import get_preset_schema, list_presets
from ..generator import (
    ALL_TAXONOMIES,
    RECOVERABLE_TAXONOMIES,
    TAXONOMY_DESCRIPTIONS,
    UNRECOVERABLE_TAXONOMIES,
)

router = APIRouter(prefix="/v1", tags=["catalog"])


@router.get("/presets", summary="List built-in JSON Schema Draft 2020-12 presets")
def presets_index() -> dict[str, dict[str, Any]]:
    return list_presets()


@router.get("/presets/{preset_name}", summary="Retrieve a single preset JSON Schema")
def preset_detail(preset_name: str) -> dict[str, Any]:
    return get_preset_schema(preset_name)


@router.get("/taxonomies", summary="List the 12 adversarial corruption taxonomies")
def taxonomies_index() -> dict[str, Any]:
    return {
        "total": len(ALL_TAXONOMIES),
        "recoverable": list(RECOVERABLE_TAXONOMIES),
        "unrecoverable": list(UNRECOVERABLE_TAXONOMIES),
        "descriptions": TAXONOMY_DESCRIPTIONS,
    }

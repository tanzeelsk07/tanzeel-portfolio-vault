"""W3C DTCG export and built-in token preset endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..config import Settings
from ..exporters import export_tokens, flatten_dtcg_tokens, load_preset_tokens
from ..metrics import METRICS
from ..schemas import ExportRequest, ExportResponse
from .dependencies import get_app_settings

router = APIRouter(prefix="/v1", tags=["tokens-and-exports"])


@router.post("/export", response_model=ExportResponse)
def export_endpoint(req: ExportRequest) -> ExportResponse:
    flat = flatten_dtcg_tokens(req.tokens)
    output = export_tokens(req.tokens, req.format, dark_tokens=req.dark_tokens)
    METRICS.record_export(req.format.value)
    return ExportResponse(format=req.format, token_count=len(flat), output=output)


@router.get("/presets")
def list_presets(settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    all_presets = load_preset_tokens(settings.presets_dir)
    items = []
    for preset_id, doc in all_presets.items():
        desc = doc.get("$description", "") if isinstance(doc, dict) else ""
        flat = flatten_dtcg_tokens(doc)
        items.append({"id": preset_id, "description": desc, "token_count": len(flat)})
    return {"presets": items}


@router.get("/presets/{preset_id}")
def get_preset(preset_id: str, settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    doc = load_preset_tokens(settings.presets_dir, preset_id=preset_id)[preset_id]
    return {"id": preset_id, "tokens": doc, "flat": flatten_dtcg_tokens(doc)}

"""Static site-name lookup built from 2026 water-company EDM data."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_DATA_PATH = Path(__file__).parent / "data" / "site_names.json"

with _DATA_PATH.open(encoding="utf-8") as _file:
    _SITE_NAMES: dict[str, str] = json.load(_file)


def get_site_name(provider_key: str, provider_site_id: Any) -> str | None:
    """Return the known display name for a provider's stable site ID."""
    if provider_site_id in (None, ""):
        return None
    site_id = str(provider_site_id).strip()
    return _SITE_NAMES.get(f"{provider_key}:{site_id}")

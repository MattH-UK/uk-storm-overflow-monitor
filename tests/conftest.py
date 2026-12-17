"""Shared pytest fixtures."""
from __future__ import annotations

import pytest

from homeassistant.core import HomeAssistant


@pytest.fixture
def mock_hass() -> HomeAssistant:
    """Return a minimal Home Assistant test double."""
    return None

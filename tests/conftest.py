"""Shared pytest configuration and compatibility for HA test fixtures."""
from __future__ import annotations

import importlib
from types import ModuleType

import habluetooth.util

# pytest-homeassistant's Bluetooth fixture still patches these legacy symbols.
# Home Assistant's current habluetooth dependency no longer exposes them.
if not hasattr(habluetooth.util, "recover_adapter"):
    habluetooth.util.recover_adapter = lambda *args, **kwargs: None

try:
    bluetooth_auto_recovery = importlib.import_module("bluetooth_auto_recovery")
except ImportError:
    bluetooth_auto_recovery = ModuleType("bluetooth_auto_recovery")
    bluetooth_auto_recovery.recover_adapter = lambda *args, **kwargs: None
    import sys
    sys.modules["bluetooth_auto_recovery"] = bluetooth_auto_recovery
elif not hasattr(bluetooth_auto_recovery, "recover_adapter"):
    bluetooth_auto_recovery.recover_adapter = lambda *args, **kwargs: None

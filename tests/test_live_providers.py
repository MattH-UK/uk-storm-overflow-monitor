"""Live provider checks are implemented in scripts/validate_live_providers.py.

They run in a dedicated GitHub Actions workflow, outside pytest-homeassistant's
network-restricted test harness. This module intentionally defines no pytest
tests so ordinary unit-test runs remain offline.
"""

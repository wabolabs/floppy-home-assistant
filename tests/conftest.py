"""Shared fixtures for Floppy tests."""

from __future__ import annotations

import os

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"

# pytest-homeassistant-custom-component ships its own `custom_components`
# package. Extend its path so Home Assistant's loader can find this repo's
# integration during tests.
import custom_components  # noqa: E402

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_CUSTOM_COMPONENTS = os.path.join(_REPO_ROOT, "custom_components")
if _REPO_CUSTOM_COMPONENTS not in custom_components.__path__:
    custom_components.__path__.append(_REPO_CUSTOM_COMPONENTS)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Make the Floppy integration discoverable in every test."""
    yield

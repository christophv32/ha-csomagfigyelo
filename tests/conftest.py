"""Shared fixtures."""
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.components.http import HomeAssistantHTTP


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True, scope="session")
def no_web_server():
    """No test needs its port. When it started during the shutdown, a timer of Home Assistant remained and failed the test."""
    with patch.object(HomeAssistantHTTP, "start", AsyncMock()):
        yield

"""Sign-in to Microsoft 365 with the user's own Entra app registration."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar

from homeassistant.components.application_credentials import AuthorizationServer
from homeassistant.core import HomeAssistant

from .const import DOMAIN, ENTRA_URL

LOGIN_URL = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/{endpoint}"

# A single tenant app can only be used through the address of its own tenant, which the
# credentials do not contain: the flow and the setup set it here.
_tenant: ContextVar[str] = ContextVar(f"{DOMAIN}_tenant", default="common")


@contextmanager
def tenant_context(tenant: str) -> Generator[None]:
    """Use this tenant for the credentials that are loaded inside."""
    token = _tenant.set(tenant)
    try:
        yield
    finally:
        _tenant.reset(token)


async def async_get_authorization_server(hass: HomeAssistant) -> AuthorizationServer:
    tenant = _tenant.get()
    return AuthorizationServer(
        authorize_url=LOGIN_URL.format(tenant=tenant, endpoint="authorize"),
        token_url=LOGIN_URL.format(tenant=tenant, endpoint="token"),
    )


async def async_get_description_placeholders(hass: HomeAssistant) -> dict[str, str]:
    """For the dialog that asks for the client id and secret."""
    return {"entra_url": ENTRA_URL}

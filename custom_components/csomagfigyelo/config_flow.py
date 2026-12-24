"""Config flow: which mailboxes to watch."""
from __future__ import annotations

from collections.abc import Mapping
import logging
import re
import time
from typing import Any

from aiohttp import ClientError
import jwt
import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_TOKEN
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import (
    MY_AUTH_CALLBACK_PATH,
    AbstractOAuth2FlowHandler,
    async_get_implementations,
)

from .application_credentials import tenant_context
from .const import (
    CONF_ACCOUNT,
    CONF_ACCOUNT_NAME,
    CONF_FORWARDERS,
    CONF_IMAP_ENTRIES,
    CONF_SETUP_IMAP,
    CONF_SHOW_CODES,
    CONF_TENANT,
    DOMAIN,
    ENTRA_URL,
    IMAP_TEMPLATE,
    OLD_IMAP_TEMPLATE,
    PERSONAL_ACCOUNTS,
)
from .m365 import SCOPES, GraphError, check_mailbox
from .parser import address_of

_LOGGER = logging.getLogger(__name__)

# Home Assistant drops the flow while it asks for the credentials, and starts it from the beginning
# afterwards (or does not start it at all): the tenant is kept until then
UNFINISHED = f"{DOMAIN}_unfinished"
UNFINISHED_FOR = 30 * 60

CREDENTIALS_URL = "https://my.home-assistant.io/redirect/application_credentials/"

IMAP_TEMPLATE_KEY = "custom_event_data_template"


def _schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    accounts = hass.config_entries.async_entries("imap")
    known = [a.entry_id for a in accounts]
    # a deleted mailbox is not among the options, so the form could not be saved with it
    selected = [i for i in d.get(CONF_IMAP_ENTRIES, known) if i in known]
    codes = {vol.Required(CONF_SHOW_CODES, default=d.get(CONF_SHOW_CODES, False)): selector.BooleanSelector()}
    if not accounts:
        return vol.Schema(codes)
    return vol.Schema(
        {
            vol.Required(CONF_IMAP_ENTRIES, default=selected): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[selector.SelectOptionDict(value=a.entry_id, label=a.title) for a in accounts],
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_SETUP_IMAP, default=d.get(CONF_SETUP_IMAP, True)): selector.BooleanSelector(),
            **codes,
        }
    )


@callback
def setup_imap(hass: HomeAssistant, user_input: dict[str, Any]) -> None:
    """Give the mailboxes the template that passes on the whole mail (an existing template is left alone)."""
    if not user_input[CONF_SETUP_IMAP]:
        return
    for entry_id in user_input[CONF_IMAP_ENTRIES]:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry and entry.domain == "imap" and entry.data.get(IMAP_TEMPLATE_KEY) in (None, "", OLD_IMAP_TEMPLATE):
            hass.config_entries.async_update_entry(entry, data={**entry.data, IMAP_TEMPLATE_KEY: IMAP_TEMPLATE})
            hass.config_entries.async_schedule_reload(entry_id)


def uses_old_template(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """A mailbox that 0.1.0 set up."""
    accounts = [hass.config_entries.async_get_entry(i) for i in entry.options.get(CONF_IMAP_ENTRIES, [])]
    return any(a and a.data.get(IMAP_TEMPLATE_KEY) == OLD_IMAP_TEMPLATE for a in accounts)


class ParcelConfigFlow(AbstractOAuth2FlowHandler, domain=DOMAIN):
    """Handle a config flow."""

    DOMAIN = DOMAIN
    VERSION = 1

    def __init__(self) -> None:
        super().__init__()
        self._tenant = ""

    @property
    def logger(self) -> logging.Logger:
        return _LOGGER

    @property
    def extra_authorize_data(self) -> dict[str, Any]:
        return {"scope": " ".join(SCOPES), "prompt": "select_account"}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if await self._credentials_just_saved():
            return await self.async_step_credentials_saved()
        return self.async_show_menu(step_id="user", menu_options=["imap", "m365", "outlook"])

    async def _credentials_just_saved(self) -> bool:
        tenant, until = self.hass.data.get(UNFINISHED, ("", 0))
        if time.time() > until:
            return False
        with tenant_context(tenant):
            if not await async_get_implementations(self.hass, DOMAIN):
                return False
        self._tenant = tenant  # the one offered here, whatever happens in another window
        return True

    async def async_step_credentials_saved(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="credentials_saved", menu_options=["sign_in", "start_over"])

    async def async_step_sign_in(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Go on where the credentials were missing."""
        self.hass.data.pop(UNFINISHED, None)
        return await self.async_step_pick_implementation()

    async def async_step_start_over(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        self.hass.data.pop(UNFINISHED, None)
        if self.source == SOURCE_RECONFIGURE:
            return await self.async_step_reconfigure()
        return await self.async_step_user()

    async def async_step_imap(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if not self.hass.config_entries.async_entries("imap"):
            return self.async_abort(reason="no_imap")
        errors = {}
        if user_input is not None:
            if user_input[CONF_IMAP_ENTRIES]:
                setup_imap(self.hass, user_input)
                return self.async_create_entry(title="Csomagfigyelő", data={}, options=user_input)
            errors = {CONF_IMAP_ENTRIES: "no_account"}
        return self.async_show_form(step_id="imap", data_schema=_schema(self.hass, user_input or {}), errors=errors)

    async def async_step_m365(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The tenant of the app registration; the client id and secret are asked for by Home Assistant."""
        errors = {}
        if user_input is not None:
            tenant = user_input[CONF_TENANT].strip().lower()
            if re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?", tenant):
                self._tenant = tenant
                return await self.async_step_pick_implementation()
            errors = {CONF_TENANT: "invalid_tenant"}
        known = (user_input or {}).get(CONF_TENANT)
        if known is None and self.source == SOURCE_RECONFIGURE:
            known = self._get_reconfigure_entry().data.get(CONF_TENANT)
            if known == PERSONAL_ACCOUNTS:
                known = None
        return self.async_show_form(
            step_id="m365",
            data_schema=vol.Schema({vol.Required(CONF_TENANT, default=known or vol.UNDEFINED): str}),
            errors=errors,
            description_placeholders={"entra_url": ENTRA_URL, "redirect_url": MY_AUTH_CALLBACK_PATH},
        )

    async def async_step_outlook(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A personal account belongs to no tenant."""
        if user_input is not None:
            self._tenant = PERSONAL_ACCOUNTS
            return await self.async_step_pick_implementation()
        return self.async_show_form(
            step_id="outlook",
            description_placeholders={"entra_url": ENTRA_URL, "redirect_url": MY_AUTH_CALLBACK_PATH},
        )

    async def async_step_pick_implementation(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        with tenant_context(self._tenant):
            result = await super().async_step_pick_implementation(user_input)
        if result["type"] is FlowResultType.ABORT and result["reason"] == "missing_credentials":
            # Home Assistant would ask for the credentials and then add the integration again, which
            # is not possible when it is already there
            if self.source == SOURCE_REAUTH:
                return self._reauth_form({"base": "credentials_first"})  # stays open until it is done
            self.hass.data[UNFINISHED] = self._tenant, time.time() + UNFINISHED_FOR
            if self.source == SOURCE_RECONFIGURE:
                return self.async_abort(
                    reason="credentials_first", description_placeholders={"credentials_url": CREDENTIALS_URL}
                )
        return result

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Add a Microsoft mailbox to the watched ones, or change it."""
        if await self._credentials_just_saved():
            return await self.async_step_credentials_saved()
        return self.async_show_menu(step_id="reconfigure", menu_options=["m365", "outlook"])

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self._reauth_form()
        self._tenant = self._get_reauth_entry().data[CONF_TENANT]
        return await self.async_step_pick_implementation()

    @callback
    def _reauth_form(self, errors: dict[str, str] | None = None) -> ConfigFlowResult:
        account = self._get_reauth_entry().data[CONF_ACCOUNT_NAME]
        return self.async_show_form(
            step_id="reauth_confirm",
            errors=errors,
            description_placeholders={"account": account, "credentials_url": CREDENTIALS_URL},
        )

    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        token = data[CONF_TOKEN]
        try:
            # straight from Microsoft over TLS, so its signature needs no check
            claims = jwt.decode(token.get("id_token", ""), options={"verify_signature": False})
            account = f"{claims.get('tid', '')}.{claims.get('oid') or claims['sub']}"
        except (jwt.InvalidTokenError, KeyError):
            return self.async_abort(reason="oauth_error")
        try:
            await check_mailbox(async_get_clientsession(self.hass), token[CONF_ACCESS_TOKEN])
        except GraphError as err:
            return self.async_abort(reason="no_mailbox", description_placeholders={"error": str(err)})
        except (ClientError, TimeoutError):
            return self.async_abort(reason="cannot_connect")
        # after the last wait, because Reconfigure could have changed the mailbox in the meantime
        if self.source == SOURCE_REAUTH and account != self._get_reauth_entry().data[CONF_ACCOUNT]:
            return self.async_abort(reason="wrong_account")

        data = {
            **data,
            CONF_TENANT: self._tenant,
            CONF_ACCOUNT: account,
            CONF_ACCOUNT_NAME: claims.get("preferred_username") or claims.get("name") or "Microsoft 365",
        }
        if self.source == SOURCE_REAUTH:
            return self._update_entry(self._get_reauth_entry(), data, "reauth_successful")
        if self.source == SOURCE_RECONFIGURE:
            return self._update_entry(self._get_reconfigure_entry(), data, "reconfigure_successful")
        return self.async_create_entry(
            title="Csomagfigyelő",
            data=data,
            options={CONF_IMAP_ENTRIES: [], CONF_SETUP_IMAP: True, CONF_SHOW_CODES: False},
        )

    @callback
    def _update_entry(self, entry: ConfigEntry, data: dict[str, Any], reason: str) -> ConfigFlowResult:
        self.hass.config_entries.async_update_entry(entry, data={**entry.data, **data})
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason=reason)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ParcelOptionsFlow()


class ParcelOptionsFlow(OptionsFlow):
    """Change the mailboxes and the pickup code setting."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            # without an IMAP mailbox the form asks only about the codes
            options = {CONF_IMAP_ENTRIES: [], CONF_SETUP_IMAP: True, **user_input}
            forwarders = [address_of(address) for address in options.get(CONF_FORWARDERS, [])]
            if not all(forwarders):
                errors[CONF_FORWARDERS] = "invalid_address"
            # with no mailbox to choose from, the deleted ones can still be let go
            if CONF_IMAP_ENTRIES in user_input and not (
                options[CONF_IMAP_ENTRIES] or CONF_TOKEN in self.config_entry.data
            ):
                errors[CONF_IMAP_ENTRIES] = "no_account"
            if not errors:
                setup_imap(self.hass, options)
                return self.async_create_entry(data={**options, CONF_FORWARDERS: forwarders})
        shown = dict(user_input or self.config_entry.options)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(self.hass, shown).extend(
                {
                    vol.Optional(CONF_FORWARDERS, description={"suggested_value": shown.get(CONF_FORWARDERS, [])}): selector.TextSelector(
                        selector.TextSelectorConfig(multiple=True)
                    )
                }
            ),
            errors=errors,
            description_placeholders={"m365": self.config_entry.data.get(CONF_ACCOUNT_NAME, "–")},
        )

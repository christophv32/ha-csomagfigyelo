"""Nothing personal stays behind."""
from datetime import timedelta

from custom_components.csomagfigyelo.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_catch_up import async_fire_time_changed
from .test_integration import ALL, imap, mail, setup  # noqa: F401


async def test_the_parcels_are_deleted(hass: HomeAssistant, imap, hass_storage, freezer):  # noqa: F811
    await setup(hass, imap, show_codes=True)
    await mail(hass, imap, "fox_ready")
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(ALL).state == "1" and DOMAIN in hass_storage  # a reload keeps them

    await mail(hass, imap, "gls_today")  # its delayed save must not bring the file back
    await hass.config_entries.async_remove(entry.entry_id)
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done(wait_background_tasks=True)
    assert DOMAIN not in hass_storage

    await setup(hass, imap)
    assert hass.states.get(ALL).state == "0"

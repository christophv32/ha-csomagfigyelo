"""The settings form."""
import pytest

from custom_components.csomagfigyelo.const import DOMAIN

from .test_integration import imap, setup  # noqa: F401


@pytest.mark.parametrize(("sent", "kept"), [({}, []), ({"forwarders": []}, []), ({"forwarders": ["en@example.com"]}, ["en@example.com"])])
async def test_forwarders_can_be_emptied(hass, imap, sent, kept):  # noqa: F811
    await setup(hass, imap)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    form = {"imap_entries": [imap.entry_id], "setup_imap": False, "show_codes": False}
    for answer in ({"forwarders": ["en@example.com", "te@example.com"]}, sent):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(flow["flow_id"], {**form, **answer})
        await hass.async_block_till_done()
    assert entry.options["forwarders"] == kept


async def test_a_wrong_address_can_be_corrected(hass, imap):  # noqa: F811
    await setup(hass, imap)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    form = {"imap_entries": [imap.entry_id], "setup_imap": False, "show_codes": False, "forwarders": ["en@example.com", "hibas"]}
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], form)
    assert flow["errors"] == {"forwarders": "invalid_address"}
    field = next(k for k in flow["data_schema"].schema if k == "forwarders")
    assert field.description["suggested_value"] == ["en@example.com", "hibas"]

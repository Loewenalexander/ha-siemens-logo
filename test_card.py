"""Die Dashboard-Karte wird vom HTTP-Server ausgeliefert und im Frontend eingetragen."""

from unittest.mock import patch

from homeassistant.setup import async_setup_component

from custom_components.siemens_logo import CARD_URL
from custom_components.siemens_logo.const import DOMAIN


async def test_card_is_served(hass, hass_client, caplog):
    assert await async_setup_component(hass, "http", {})
    with patch("homeassistant.components.frontend.add_extra_js_url") as add_js:
        assert await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()
    assert "Dashboard-Karte konnte nicht" not in caplog.text
    assert add_js.call_args.args[1].startswith(CARD_URL + "?v=")
    client = await hass_client()
    resp = await client.get(CARD_URL)
    assert resp.status == 200
    assert "logo-rollo-card" in await resp.text()

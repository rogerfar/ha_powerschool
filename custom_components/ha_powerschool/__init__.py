"""
PowerSchool grades for Home Assistant.

For more details about this integration, please refer to
https://github.com/rogerfar/ha_powerschool
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import PowerSchoolClient
from .const import CONF_SERVER_URL
from .coordinator import PowerSchoolCoordinator
from .data import PowerSchoolRuntimeData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import PowerSchoolConfigEntry

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: PowerSchoolConfigEntry) -> bool:
    """Set up PowerSchool from a config entry."""
    client = PowerSchoolClient(
        server_url=entry.data[CONF_SERVER_URL],
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        # A dedicated session keeps this account's login cookies separate from
        # other integrations and other PowerSchool accounts.
        session=async_create_clientsession(hass),
    )
    coordinator = PowerSchoolCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = PowerSchoolRuntimeData(client=client, coordinator=coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: PowerSchoolConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

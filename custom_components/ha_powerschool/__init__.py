"""The PowerSchool integration: grades from a PowerSchool parent portal."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import PowerSchoolClient
from .const import CONF_SERVER_URL, DOMAIN
from .coordinator import PowerSchoolCoordinator
from .data import PowerSchoolRuntimeData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import DeviceEntry

    from .data import PowerSchoolConfigEntry

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: PowerSchoolConfigEntry) -> bool:
    """Set up PowerSchool from a config entry."""
    client = PowerSchoolClient(
        server_url=entry.data[CONF_SERVER_URL],
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        # Own cookie jar: the portal login is cookie based, and the shared
        # session would mix cookies between accounts and integrations.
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


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PowerSchoolConfigEntry,
    device_entry: DeviceEntry,
) -> bool:
    """Allow removing a student device once the student is gone from the account."""
    current = {
        f"{entry.unique_id}_{student_id}"
        for student_id in entry.runtime_data.coordinator.data.students
    }
    return not any(
        domain == DOMAIN and identifier in current
        for domain, identifier in device_entry.identifiers
    )

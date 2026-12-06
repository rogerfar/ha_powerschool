"""DataUpdateCoordinator for ha_powerschool."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    PowerSchoolAuthenticationError,
    PowerSchoolClient,
    PowerSchoolError,
)
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, LOGGER
from .models import PowerSchoolData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import PowerSchoolConfigEntry


class PowerSchoolCoordinator(DataUpdateCoordinator[PowerSchoolData]):
    """Polls PowerSchool once for all entities of an account."""

    config_entry: PowerSchoolConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: PowerSchoolConfigEntry,
        client: PowerSchoolClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> PowerSchoolData:
        """Fetch the latest grades."""
        try:
            return await self.client.async_get_data()
        except PowerSchoolAuthenticationError as err:
            # Starts the reauth flow in the UI.
            raise ConfigEntryAuthFailed(err) from err
        except PowerSchoolError as err:
            raise UpdateFailed(err) from err

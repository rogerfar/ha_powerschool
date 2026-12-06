"""DataUpdateCoordinator for PowerSchool."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PowerSchoolAuthenticationError, PowerSchoolError
from .const import DOMAIN, LOGGER, SCAN_INTERVAL
from .models import PowerSchoolData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .api import PowerSchoolClient
    from .data import PowerSchoolConfigEntry


class PowerSchoolCoordinator(DataUpdateCoordinator[PowerSchoolData]):
    """Fetch all students and grades for one parent account."""

    config_entry: PowerSchoolConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PowerSchoolConfigEntry,
        client: PowerSchoolClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> PowerSchoolData:
        """Fetch the latest data."""
        try:
            return await self.client.async_get_data()
        except PowerSchoolAuthenticationError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except PowerSchoolError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="update_failed"
            ) from err

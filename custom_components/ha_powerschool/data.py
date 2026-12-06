"""Runtime data types for ha_powerschool."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from .api import PowerSchoolClient
    from .coordinator import PowerSchoolCoordinator


type PowerSchoolConfigEntry = ConfigEntry[PowerSchoolRuntimeData]


@dataclass
class PowerSchoolRuntimeData:
    """Objects shared by the platforms of one config entry."""

    client: PowerSchoolClient
    coordinator: PowerSchoolCoordinator

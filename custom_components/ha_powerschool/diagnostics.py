"""Diagnostics for PowerSchool."""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import PowerSchoolConfigEntry

TO_REDACT = {CONF_PASSWORD, CONF_USERNAME, "name", "teacher", "title", "unique_id"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PowerSchoolConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry, without names or credentials."""
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "data": async_redact_data(
            asdict(entry.runtime_data.coordinator.data), TO_REDACT
        ),
    }

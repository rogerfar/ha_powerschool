"""Binary sensor platform for ha_powerschool."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .entity import PowerSchoolStudentEntity, async_add_discovered_entities

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity import Entity
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .coordinator import PowerSchoolCoordinator
    from .data import PowerSchoolConfigEntry
    from .models import PowerSchoolData


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PowerSchoolConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one 'missing assignments' problem sensor per student."""
    coordinator = entry.runtime_data.coordinator

    def discover(data: PowerSchoolData) -> Iterator[tuple[str, Callable[[], Entity]]]:
        for student_id in data.students:
            yield (
                student_id,
                lambda s=student_id: MissingAssignmentsBinarySensor(coordinator, s),
            )

    async_add_discovered_entities(entry, async_add_entities, discover)


class MissingAssignmentsBinarySensor(PowerSchoolStudentEntity, BinarySensorEntity):
    """On when the student has any missing assignment; handy for automations."""

    _attr_translation_key = "has_missing_assignments"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: PowerSchoolCoordinator, student_id: str) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, student_id)
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_{student_id}_has_missing_assignments"
        )

    @property
    def is_on(self) -> bool | None:
        """Return True if any assignment is missing."""
        student = self.student
        return student.missing_assignments > 0 if student else None

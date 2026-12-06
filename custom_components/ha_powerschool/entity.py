"""Base entity for ha_powerschool: one device per student."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN
from .coordinator import PowerSchoolCoordinator

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from homeassistant.helpers.entity import Entity
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .data import PowerSchoolConfigEntry
    from .models import PowerSchoolData, Student


class PowerSchoolStudentEntity(CoordinatorEntity[PowerSchoolCoordinator]):
    """An entity that belongs to one student's device."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: PowerSchoolCoordinator, student_id: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.student_id = student_id
        student = coordinator.data.students[student_id]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{coordinator.config_entry.entry_id}_{student_id}")},
            name=student.name,
            manufacturer="PowerSchool",
            model=f"Grade {student.grade_level}" if student.grade_level else None,
        )

    @property
    def student(self) -> Student | None:
        """The student's latest data, or None if no longer on the account."""
        return self.coordinator.data.students.get(self.student_id)

    @property
    def available(self) -> bool:
        """Unavailable when the update failed or the student disappeared."""
        return super().available and self.student is not None


def async_add_discovered_entities(
    entry: PowerSchoolConfigEntry,
    async_add_entities: AddEntitiesCallback,
    discover: Callable[[PowerSchoolData], Iterable[tuple[str, Callable[[], Entity]]]],
) -> None:
    """
    Add entities now and whenever new students or courses appear.

    `discover` yields (key, factory) pairs; each key is added only once, so
    a new term's courses show up without reloading the integration.
    """
    coordinator = entry.runtime_data.coordinator
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        new: list[Entity] = []
        for key, factory in discover(coordinator.data):
            if key not in known:
                known.add(key)
                new.append(factory())
        if new:
            async_add_entities(new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))

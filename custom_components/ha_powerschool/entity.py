"""Base entity for PowerSchool."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PowerSchoolCoordinator

if TYPE_CHECKING:
    from .models import Student


class PowerSchoolStudentEntity(CoordinatorEntity[PowerSchoolCoordinator]):
    """An entity that belongs to one student's device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PowerSchoolCoordinator, student: Student) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._student_id = student.id
        # The entry unique ID is the server + account, so a student ID can't
        # collide between two districts or two parent accounts.
        self._id_prefix = f"{coordinator.config_entry.unique_id}_{student.id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._id_prefix)},
            name=student.name,
            manufacturer="PowerSchool",
            model=student.school,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def student(self) -> Student | None:
        """Return the student's latest data, or None if they left the account."""
        return self.coordinator.data.students.get(self._student_id)

    @property
    def available(self) -> bool:
        """Return True while the student is still on the account."""
        return super().available and self.student is not None

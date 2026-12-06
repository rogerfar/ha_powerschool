"""Sensor platform for ha_powerschool: course grades and missing work."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE

from .entity import PowerSchoolStudentEntity, async_add_discovered_entities

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity import Entity
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .coordinator import PowerSchoolCoordinator
    from .data import PowerSchoolConfigEntry
    from .models import Course, PowerSchoolData


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PowerSchoolConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up grade sensors for every student and course."""
    coordinator = entry.runtime_data.coordinator

    def discover(data: PowerSchoolData) -> Iterator[tuple[str, Callable[[], Entity]]]:
        for student_id, student in data.students.items():
            yield (
                f"{student_id}_missing",
                lambda s=student_id: MissingAssignmentsSensor(coordinator, s),
            )
            for course_id in student.courses:
                yield (
                    f"{student_id}_{course_id}",
                    lambda s=student_id, c=course_id: CourseGradeSensor(
                        coordinator, s, c
                    ),
                )

    async_add_discovered_entities(entry, async_add_entities, discover)


class CourseGradeSensor(PowerSchoolStudentEntity, SensorEntity):
    """Current percentage in one course; letter grade etc. as attributes."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:school"

    def __init__(
        self, coordinator: PowerSchoolCoordinator, student_id: str, course_id: str
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, student_id)
        self.course_id = course_id
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_{student_id}_{course_id}_grade"
        )

    @property
    def course(self) -> Course | None:
        """The course's latest data, or None once it has left the schedule."""
        student = self.student
        return student.courses.get(self.course_id) if student else None

    @property
    def available(self) -> bool:
        """Unavailable once the course is no longer on the schedule."""
        return super().available and self.course is not None

    @property
    def name(self) -> str | None:
        """Use the course name, e.g. 'Alex Mathematics 7'."""
        course = self.course
        return course.name if course else self.course_id

    @property
    def native_value(self) -> float | None:
        """Return the current percentage."""
        course = self.course
        return course.percent if course else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return grade details."""
        course = self.course
        if course is None:
            return None
        return {
            "letter_grade": course.letter_grade,
            "teacher": course.teacher,
            "period": course.period,
            "term": course.term,
            "missing_assignments": course.missing_assignments,
        }


class MissingAssignmentsSensor(PowerSchoolStudentEntity, SensorEntity):
    """Number of missing assignments across all of a student's courses."""

    _attr_translation_key = "missing_assignments"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: PowerSchoolCoordinator, student_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, student_id)
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_{student_id}_missing_assignments"
        )

    @property
    def native_value(self) -> int | None:
        """Return the count."""
        student = self.student
        return student.missing_assignments if student else None

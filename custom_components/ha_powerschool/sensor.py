"""Sensors for PowerSchool: grades per course and missing assignments per student."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.core import callback

from .entity import PowerSchoolStudentEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import PowerSchoolCoordinator
    from .data import PowerSchoolConfigEntry
    from .models import Course, Student

# Read-only, coordinator-backed: no limit needed.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PowerSchoolConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors, and add new ones when students or courses appear."""
    coordinator = entry.runtime_data.coordinator
    known: set[tuple[str, ...]] = set()

    @callback
    def _add_new_entities() -> None:
        entities: list[SensorEntity] = []
        for student in coordinator.data.students.values():
            if (student.id,) not in known:
                known.add((student.id,))
                entities.append(MissingAssignmentsSensor(coordinator, student))
            for course in student.courses.values():
                if (student.id, course.id, "grade") not in known:
                    known.add((student.id, course.id, "grade"))
                    entities.append(CourseGradeSensor(coordinator, student, course))
                # Many districts (standards-based grading) never show a
                # percentage; only add the sensor once one appears.
                if (
                    course.percent is not None
                    and (student.id, course.id, "percent") not in known
                ):
                    known.add((student.id, course.id, "percent"))
                    entities.append(CoursePercentSensor(coordinator, student, course))
        if entities:
            async_add_entities(entities)

    _add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_entities))


class MissingAssignmentsSensor(PowerSchoolStudentEntity, SensorEntity):
    """Number of missing assignments across all of a student's courses."""

    _attr_translation_key = "missing_assignments"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: PowerSchoolCoordinator, student: Student) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, student)
        self._attr_unique_id = f"{self._id_prefix}_missing_assignments"

    @property
    def native_value(self) -> int | None:
        """Return the number of missing assignments."""
        student = self.student
        return student.missing_assignments if student else None


class _CourseSensor(PowerSchoolStudentEntity, SensorEntity):
    """Shared code for sensors about one course."""

    _key: str

    def __init__(
        self, coordinator: PowerSchoolCoordinator, student: Student, course: Course
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, student)
        self._course_id = course.id
        self._attr_unique_id = f"{self._id_prefix}_{course.id}_{self._key}"
        self._attr_translation_key = self._key
        self._attr_translation_placeholders = {"course": course.name}

    @property
    def course(self) -> Course | None:
        """Return the course's latest data, or None if it was dropped."""
        student = self.student
        return student.courses.get(self._course_id) if student else None

    @property
    def available(self) -> bool:
        """Return True while the student is still enrolled in the course."""
        return super().available and self.course is not None

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return the course details."""
        course = self.course
        if course is None:
            return {}
        return {"teacher": course.teacher, "period": course.period, "term": course.term}


class CoursePercentSensor(_CourseSensor):
    """Current grade in a course, as a percentage."""

    _key = "course_percent"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    @property
    def native_value(self) -> float | None:
        """Return the percentage."""
        course = self.course
        return course.percent if course else None


class CourseGradeSensor(_CourseSensor):
    """Current grade in a course: a letter or a proficiency code like PRG."""

    _key = "course_grade"

    @property
    def native_value(self) -> str | None:
        """Return the grade."""
        course = self.course
        return course.letter_grade if course else None

"""Data models returned by the PowerSchool client."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Course:
    """A course (section) a student is enrolled in, with the current grade."""

    id: str  # Stable PowerSchool section ID; used in entity unique IDs.
    name: str
    teacher: str | None = None
    period: str | None = None
    term: str | None = None
    percent: float | None = None
    letter_grade: str | None = None
    missing_assignments: int = 0


@dataclass(frozen=True, slots=True)
class Student:
    """A student linked to the parent account."""

    id: str  # Stable PowerSchool student ID; used in device identifiers.
    name: str
    school: str | None = None
    grade_level: str | None = None
    courses: dict[str, Course] = field(default_factory=dict)

    @property
    def missing_assignments(self) -> int:
        """Total missing assignments across all courses."""
        return sum(course.missing_assignments for course in self.courses.values())


@dataclass(frozen=True, slots=True)
class PowerSchoolData:
    """Everything fetched in one coordinator update."""

    students: dict[str, Student] = field(default_factory=dict)

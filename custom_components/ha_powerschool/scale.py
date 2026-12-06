"""
Proficiency scale for standards-based grades.

Rocky View Schools (Alberta) grades learner outcomes and courses with codes
instead of percentages. Names and ranges are from the division's parent guides
"Communication of Student Learning: K-9 / HS Parent Guide to Real-Time
Reporting". The K-9 guide lists the codes and names; the percentage ranges are
from the high-school guide, so for K-9 the percentage is an approximation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProficiencyLevel:
    """One level of the scale."""

    name: str
    percent_low: int
    percent_high: int

    @property
    def percent_estimate(self) -> int:
        """Middle of the range, rounded up: 90-100 gives 95, 80-89 gives 85."""
        return -(-(self.percent_low + self.percent_high) // 2)


# Best to worst.
PROFICIENCY_SCALE: dict[str, ProficiencyLevel] = {
    "MAS": ProficiencyLevel("Mastering", 90, 100),
    "ADV": ProficiencyLevel("Advancing", 80, 89),
    "PRG": ProficiencyLevel("Progressing", 70, 79),
    "EMG": ProficiencyLevel("Emerging", 60, 69),
    "BEG": ProficiencyLevel("Beginning", 50, 59),
    "LIM": ProficiencyLevel("Limited", 40, 49),
    "NM": ProficiencyLevel("Not Meeting Outcome", 0, 39),
}

# Codes that mean "no grade" rather than a level.
PROFICIENCY_NO_LEVEL: dict[str, str] = {"IE": "Insufficient Evidence"}

"""
Pydantic schemas used for VALIDATED OUTPUT.

- Tool outputs (study time, days until exam, study plan) are built as these
  models first, so wrong results fail loudly instead of reaching the agent.
- AgentResponse is the structured final response of the agent
  (answer + sources + tools used).
"""

from typing import Optional

from pydantic import BaseModel, Field, model_validator


# ------------------------------------------------------------------
# Agent response
# ------------------------------------------------------------------

class Source(BaseModel):
    document_name: str
    page_number: Optional[int] = None


class AgentResponse(BaseModel):
    answer: str
    sources: list[Source] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)


# ------------------------------------------------------------------
# Calculator outputs
# ------------------------------------------------------------------

class StudyTimeResult(BaseModel):
    hours_per_day: float = Field(gt=0)
    number_of_days: int = Field(gt=0)
    total_hours: float = Field(gt=0)

    @model_validator(mode="after")
    def check_total(self):
        expected = self.hours_per_day * self.number_of_days
        if abs(self.total_hours - expected) > 0.01:
            raise ValueError("total_hours does not match hours_per_day * number_of_days")
        return self


class DaysUntilExamResult(BaseModel):
    today: str
    exam_date: str
    calendar_days: int = Field(ge=1)
    excluded_weekdays: list[str] = Field(default_factory=list)
    study_days: int = Field(ge=1)

    @model_validator(mode="after")
    def check_days(self):
        if self.study_days > self.calendar_days:
            raise ValueError("study_days cannot be larger than calendar_days")
        return self


# ------------------------------------------------------------------
# Study planner outputs
# ------------------------------------------------------------------

class LecturePortion(BaseModel):
    lecture: str = Field(..., description="Lecture name or number (e.g., 'Lecture 1' or 'Intro to AI')")
    hours: float = Field(gt=0)


class DayPlan(BaseModel):
    day: str = Field(..., description="Day number or date (e.g., 'Day 1' or '2026-12-15')")
    lectures: list[LecturePortion]
    revision_hours: float = Field(ge=0)
    total_hours: float = Field(gt=0)

    @model_validator(mode="after")
    def check_day_total(self):
        """Ensures total_hours matches the sum of lectures + revision for this day."""
        scheduled = sum(p.hours for p in self.lectures)
        expected = scheduled + self.revision_hours
        if abs(self.total_hours - expected) > 0.01:
            raise ValueError(
                f"Day {self.day} total_hours ({self.total_hours}) does not match "
                f"lectures ({scheduled}) + revision ({self.revision_hours})"
            )
        return self


class StudyPlanResult(BaseModel):
    number_of_lectures: int = Field(gt=0)
    number_of_days: int = Field(gt=0)
    hours_per_day: float = Field(gt=0)
    revision_percentage: int = Field(ge=0, le=50)
    total_hours: float = Field(gt=0)
    learning_hours: float = Field(gt=0)
    revision_hours: float = Field(ge=0)
    hours_per_lecture: float = Field(gt=0)
    days: list[DayPlan]

    @model_validator(mode="after")
    def check_plan(self):
        """Validates the overall structure and time distribution of the plan."""
        if len(self.days) != self.number_of_days:
            raise ValueError("The plan must contain one entry per study day")

        scheduled = sum(p.hours for d in self.days for p in d.lectures)
        if abs(scheduled - self.learning_hours) > 0.01:
            raise ValueError("Scheduled learning time does not match learning_hours")

        if abs(self.learning_hours + self.revision_hours - self.total_hours) > 0.01:
            raise ValueError("Learning + revision time does not match total_hours")

        return self

    @model_validator(mode="after")
    def check_revision(self):
        """Ensures revision_hours exactly matches the requested revision_percentage."""
        expected_revision = self.total_hours * self.revision_percentage / 100
        if abs(self.revision_hours - expected_revision) > 0.01:
            raise ValueError(
                f"revision_hours ({self.revision_hours}) does not match "
                f"revision_percentage ({self.revision_percentage}% of {self.total_hours}h = {expected_revision}h)"
            )
        return self

    @model_validator(mode="after")
    def check_hours_per_lecture(self):
        """Ensures hours_per_lecture is mathematically correct based on learning_hours."""
        expected = self.learning_hours / self.number_of_lectures
        if abs(self.hours_per_lecture - expected) > 0.01:
            raise ValueError(
                f"hours_per_lecture ({self.hours_per_lecture}) does not match "
                f"learning_hours / number_of_lectures ({self.learning_hours} / {self.number_of_lectures} = {expected})"
            )
        return self
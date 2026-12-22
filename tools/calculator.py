from datetime import date, datetime, timedelta
from typing import Optional

from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import tool

from schemas import StudyTimeResult, DaysUntilExamResult


WEEKDAYS = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday"
]

MAX_DAYS = 365


# ==========================================
# TOOL 1: TOTAL STUDY TIME
# ==========================================

class StudyTimeInput(BaseModel):
    hours_per_day: float = Field(
        gt=0,
        le=24,
        description="Available study hours per day"
    )

    number_of_days: int = Field(
        gt=0,
        le=365,
        description="Number of available study days"
    )


@tool(args_schema=StudyTimeInput)
def calculate_study_time(
    hours_per_day: float,
    number_of_days: int
) -> str:
    """Calculate the total available study hours."""

    result = StudyTimeResult(
        hours_per_day=hours_per_day,
        number_of_days=number_of_days,
        total_hours=hours_per_day * number_of_days
    )

    return (
        f"You have {result.total_hours} total study hours "
        f"over {result.number_of_days} days."
    )


# ==========================================
# TOOL 2: STUDY DAYS UNTIL THE EXAM
# ==========================================

class DaysUntilExamInput(BaseModel):
    exam_date: str = Field(
        description="Exam date in YYYY-MM-DD format, for example 2027-01-20"
    )

    excluded_weekdays: list[str] = Field(
        default_factory=list,
        description=(
            "Weekdays the student will NOT study, for example "
            "['Friday']. Leave empty to count every day."
        )
    )

    @field_validator("exam_date")
    @classmethod
    def check_exam_date(cls, value: str) -> str:
        value = value.strip()

        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            raise ValueError("exam_date must be in YYYY-MM-DD format")

        return value

    @field_validator("excluded_weekdays")
    @classmethod
    def check_weekdays(cls, values: list[str]) -> list[str]:
        cleaned = []

        for name in values:
            day = name.strip().capitalize()

            if day not in WEEKDAYS:
                raise ValueError(f"Invalid weekday: {name}")

            cleaned.append(day)

        return cleaned


@tool(args_schema=DaysUntilExamInput)
def calculate_days_until_exam(
    exam_date: str,
    excluded_weekdays: Optional[list[str]] = None
) -> str:
    """
    Calculate how many study days are available from today until the exam.
    The exam day itself is not counted. Optionally skip certain weekdays.
    Use this BEFORE creating a study plan when the student gives an exam date.
    """

    excluded_weekdays = excluded_weekdays or []

    exam = datetime.strptime(exam_date, "%Y-%m-%d").date()
    today = date.today()

    calendar_days = (exam - today).days

    if calendar_days <= 0:
        return (
            f"Error: the exam date {exam_date} is today or in the past "
            f"(today is {today.isoformat()}). Please give a future date."
        )

    if calendar_days > MAX_DAYS:
        return (
            f"Error: the exam is {calendar_days} days away, which is more "
            f"than the supported maximum of {MAX_DAYS} days."
        )

    study_days = sum(
        1
        for offset in range(calendar_days)
        if WEEKDAYS[(today + timedelta(days=offset)).weekday()]
        not in excluded_weekdays
    )

    if study_days == 0:
        return "Error: no study days are left after excluding those weekdays."

    result = DaysUntilExamResult(
        today=today.isoformat(),
        exam_date=exam_date,
        calendar_days=calendar_days,
        excluded_weekdays=excluded_weekdays,
        study_days=study_days
    )

    message = (
        f"Today is {result.today}. The exam is on {result.exam_date}, "
        f"which is {result.calendar_days} days away. "
        f"Available study days: {result.study_days}"
    )

    if result.excluded_weekdays:
        message += f" (excluding {', '.join(result.excluded_weekdays)})"

    return message + "."
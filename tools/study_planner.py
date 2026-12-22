
from pydantic import BaseModel, Field, ValidationError
from langchain_core.tools import tool

from schemas import StudyPlanResult, DayPlan, LecturePortion


EPSILON = 0.000001


class StudyPlanInput(BaseModel):

    number_of_lectures: int = Field(
        gt=0,
        le=100,
        description="Total number of lectures"
    )

    number_of_days: int = Field(
        gt=0,
        le=365,
        description="Available study days"
    )

    hours_per_day: float = Field(
        gt=0,
        le=24,
        description="Available study hours per day"
    )

    revision_percentage: int = Field(
        default=20,
        ge=0,
        le=50,
        description="Percentage of total time reserved for revision"
    )


def build_plan(
    number_of_lectures: int,
    number_of_days: int,
    hours_per_day: float,
    revision_percentage: int
) -> StudyPlanResult:
    """Build the plan as a validated object."""

    total_hours = number_of_days * hours_per_day

    revision_hours = total_hours * revision_percentage / 100
    learning_hours = total_hours - revision_hours

    hours_per_lecture = learning_hours / number_of_lectures

    daily_learning = learning_hours / number_of_days
    daily_revision = revision_hours / number_of_days

    days = []

    lecture_index = 0
    remaining_in_lecture = hours_per_lecture

    for day in range(1, number_of_days + 1):

        learning_remaining = daily_learning
        portions = []

        while learning_remaining > EPSILON and lecture_index < number_of_lectures:

            portion = min(learning_remaining, remaining_in_lecture)

            portions.append(
                LecturePortion(
                    lecture=f"Lecture {lecture_index + 1}",  # ✅ تم التعديل لـ string
                    hours=portion
                )
            )

            learning_remaining -= portion
            remaining_in_lecture -= portion

            if remaining_in_lecture < EPSILON:
                lecture_index += 1
                remaining_in_lecture = hours_per_lecture

        days.append(
            DayPlan(
                day=f"Day {day}",  # ✅ تم التعديل لـ string
                lectures=portions,
                revision_hours=daily_revision,
                total_hours=hours_per_day
            )
        )

    # Validation of the totals happens inside StudyPlanResult
    return StudyPlanResult(
        number_of_lectures=number_of_lectures,
        number_of_days=number_of_days,
        hours_per_day=hours_per_day,
        revision_percentage=revision_percentage,
        total_hours=total_hours,
        learning_hours=learning_hours,
        revision_hours=revision_hours,
        hours_per_lecture=hours_per_lecture,
        days=days
    )


def format_plan(plan: StudyPlanResult) -> str:
    """Convert the validated plan to readable text."""

    lines = [
        "SMART STUDY PLAN",
        "=" * 35,
        f"Total lectures: {plan.number_of_lectures}",
        f"Study days: {plan.number_of_days}",
        f"Hours per day: {plan.hours_per_day:.2f}",
        f"Total available hours: {plan.total_hours:.2f}",
        f"Learning hours: {plan.learning_hours:.2f}",
        f"Revision hours: {plan.revision_hours:.2f}",
        f"Learning time per lecture: {plan.hours_per_lecture:.2f}",
        "",
        "DAILY SCHEDULE",
        "=" * 35
    ]

    for day in plan.days:
        lines.append(f"\n{day.day}:")  # ✅ تم التعديل (day.day هو "Day 1" بالفعل)

        for portion in day.lectures:
            lines.append(
                f"  - {portion.lecture}: {portion.hours:.2f} hours"  # ✅ تم التعديل
            )

        lines.append(f"  - Revision: {day.revision_hours:.2f} hours")
        lines.append(f"  - Total: {day.total_hours:.2f} hours")

    scheduled_learning = sum(
        p.hours for d in plan.days for p in d.lectures
    )
    scheduled_revision = sum(d.revision_hours for d in plan.days)

    lines.extend([
        "",
        "TIME VERIFICATION",
        "=" * 35,
        f"Total learning time: {scheduled_learning:.2f} hours",
        f"Total revision time: {scheduled_revision:.2f} hours",
        f"Total scheduled time: {scheduled_learning + scheduled_revision:.2f} hours",
        f"Expected total time: {plan.total_hours:.2f} hours"
    ])

    return "\n".join(lines)


@tool(args_schema=StudyPlanInput)
def create_study_plan(
    number_of_lectures: int,
    number_of_days: int,
    hours_per_day: float,
    revision_percentage: int = 20
) -> str:
    """
    Create a balanced study plan with accurate daily time allocation.
    If the student gave an exam date, first use calculate_days_until_exam to get
    number_of_days. If the student did not say how many lectures there are,
    first use list_available_lectures to get the number of lectures.
    """

    try:
        plan = build_plan(
            number_of_lectures,
            number_of_days,
            hours_per_day,
            revision_percentage
        )
    except ValidationError as error:
        return f"Error: the study plan could not be validated: {error}"

    return format_plan(plan)
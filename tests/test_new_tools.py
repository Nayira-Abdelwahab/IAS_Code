"""
Tests for the date calculator, the validated study plan,
the list_available_lectures tool, and the structured agent output.

Run from the project root:  pytest tests/test_new_tools.py
"""

from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from tools.calculator import calculate_days_until_exam
from tools.study_planner import create_study_plan, build_plan
from tools import list_lectures
from schemas import AgentResponse, Source


# ---------- calculate_days_until_exam ----------

def test_days_until_exam_future_date():
    exam = (date.today() + timedelta(days=10)).isoformat()

    result = calculate_days_until_exam.invoke({"exam_date": exam})

    assert "10 days away" in result
    assert "Available study days: 10" in result


def test_days_until_exam_excludes_weekdays():
    exam = (date.today() + timedelta(days=14)).isoformat()

    result = calculate_days_until_exam.invoke({
        "exam_date": exam,
        "excluded_weekdays": ["friday"]
    })

    # 14 days always contain exactly two Fridays
    assert "Available study days: 12" in result
    assert "Friday" in result


def test_days_until_exam_past_date_returns_error():
    past = (date.today() - timedelta(days=1)).isoformat()

    result = calculate_days_until_exam.invoke({"exam_date": past})

    assert result.startswith("Error")


def test_days_until_exam_today_returns_error():
    result = calculate_days_until_exam.invoke(
        {"exam_date": date.today().isoformat()}
    )

    assert result.startswith("Error")


def test_days_until_exam_too_far_returns_error():
    far = (date.today() + timedelta(days=400)).isoformat()

    result = calculate_days_until_exam.invoke({"exam_date": far})

    assert result.startswith("Error")


def test_days_until_exam_invalid_format_is_rejected():
    with pytest.raises(ValidationError):
        calculate_days_until_exam.invoke({"exam_date": "20/01/2027"})


def test_days_until_exam_invalid_weekday_is_rejected():
    exam = (date.today() + timedelta(days=5)).isoformat()

    with pytest.raises(ValidationError):
        calculate_days_until_exam.invoke({
            "exam_date": exam,
            "excluded_weekdays": ["Funday"]
        })


# ---------- study planner (validated output) ----------

def test_plan_totals_match():
    plan = build_plan(7, 5, 3.0, 20)

    scheduled = sum(p.hours for d in plan.days for p in d.lectures)

    assert len(plan.days) == 5
    assert scheduled == pytest.approx(plan.learning_hours)
    assert plan.revision_hours == pytest.approx(3.0)


def test_plan_every_lecture_is_scheduled():
    plan = build_plan(10, 3, 4.5, 50)

    lectures = {p.lecture for d in plan.days for p in d.lectures}

    # ✅ تم التعديل: نقارن مع strings مش ints
    assert lectures == {f"Lecture {i}" for i in range(1, 11)}


def test_plan_text_contains_sections():
    text = create_study_plan.invoke({
        "number_of_lectures": 4,
        "number_of_days": 2,
        "hours_per_day": 2,
        "revision_percentage": 25
    })

    assert "SMART STUDY PLAN" in text
    assert "DAILY SCHEDULE" in text
    assert "TIME VERIFICATION" in text


def test_plan_invalid_input_is_rejected():
    with pytest.raises(ValidationError):
        create_study_plan.invoke({
            "number_of_lectures": 0,
            "number_of_days": 5,
            "hours_per_day": 3
        })


# ---------- list_available_lectures ----------

def test_list_lectures_returns_names_and_count(monkeypatch):
    monkeypatch.setattr(
        list_lectures,
        "get_available_lectures",
        lambda: ["lecture1.pdf", "lecture2.pdf"]
    )

    result = list_lectures.list_available_lectures.invoke({})

    assert "Available lectures (2)" in result
    assert "lecture1.pdf" in result


def test_list_lectures_empty(monkeypatch):
    monkeypatch.setattr(list_lectures, "get_available_lectures", lambda: [])

    result = list_lectures.list_available_lectures.invoke({})

    assert "No lectures" in result


def test_list_lectures_error_is_handled(monkeypatch):
    def broken():
        raise RuntimeError("database offline")

    monkeypatch.setattr(list_lectures, "get_available_lectures", broken)

    result = list_lectures.list_available_lectures.invoke({})

    assert "Could not list" in result


# ---------- structured agent output ----------

def test_agent_response_schema():
    response = AgentResponse(
        answer="Test answer",
        sources=[Source(document_name="lec1.pdf", page_number=5)],
        tools_used=["search_study_material_mcp"]
    )

    data = response.model_dump()

    assert data["sources"][0]["document_name"] == "lec1.pdf"
    assert data["tools_used"] == ["search_study_material_mcp"]


def test_agent_response_requires_answer():
    with pytest.raises(ValidationError):
        AgentResponse()
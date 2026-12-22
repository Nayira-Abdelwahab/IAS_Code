
from tools.study_planner import create_study_plan

result = create_study_plan.invoke({
    "number_of_lectures": 6,
    "number_of_days": 5,
    "hours_per_day": 3,
    "revision_percentage": 20
})

print(result)

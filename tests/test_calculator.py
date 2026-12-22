
from tools.calculator import calculate_study_time

result = calculate_study_time.invoke({
    "hours_per_day": 3,
    "number_of_days": 5
})

print(result)

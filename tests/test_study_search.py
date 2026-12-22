
from tools.study_search import search_study_material


# Test 1: Search across all lectures
print("=" * 50)
print("TEST 1: SEARCH ALL LECTURES")
print("=" * 50)

result = search_study_material.invoke({
    "question": "What is virtualization?"
})

print(result)


# Test 2: Search inside one specific lecture
print("\n" + "=" * 50)
print("TEST 2: SEARCH SPECIFIC LECTURE")
print("=" * 50)

result = search_study_material.invoke({
    "question": "What is virtualization?",
    "lecture_name": "Cloud Computing Lec6.pdf"
})

print(result)

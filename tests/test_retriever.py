
from rag.retriever import (
    get_available_lectures,
    search_documents
)


print("AVAILABLE LECTURES")
lectures = get_available_lectures()

for lecture in lectures:
    print("-", lecture)


question = "What is virtualization in cloud computing?"


print("\n1. AUTOMATIC SEARCH")
results = search_documents(question, k=3)

for doc in results:
    print(
        doc.metadata.get("source"),
        "| Page:",
        doc.metadata.get("page")
    )


print("\n2. SPECIFIC LECTURE SEARCH")

selected_lecture = "Cloud Computing Lec6.pdf"

results = search_documents(
    question,
    lecture_name=selected_lecture,
    k=3
)

for doc in results:
    print(
        doc.metadata.get("source"),
        "| Page:",
        doc.metadata.get("page")
    )


print("\n3. ALL LECTURES SEARCH")

results = search_documents(
    question,
    lecture_name=None,
    k=3
)

for doc in results:
    print(
        doc.metadata.get("source"),
        "| Page:",
        doc.metadata.get("page")
    )

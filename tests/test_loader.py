
from rag.loader import load_documents

documents = load_documents()

print("Total loaded pages/documents:", len(documents))

for doc in documents[:3]:
    print("\nSource:", doc.metadata.get("source"))
    print("Content preview:", doc.page_content[:200])

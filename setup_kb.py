"""
Build the ChromaDB knowledge base from scratch.
Run once: python setup_kb.py
"""

from rag.retriever import create_vector_store

if __name__ == "__main__":
    print("Building knowledge base...")
    store = create_vector_store()
    print("Done!")